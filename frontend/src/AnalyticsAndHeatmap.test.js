import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import ActivityHeatmap from "./components/ActivityHeatmap";
import API from "./api/axios";

jest.mock("./api/axios", () => ({
  __esModule: true,
  default: {
    get: jest.fn(),
  },
}));

describe("ActivityHeatmap", () => {
  afterEach(() => {
    jest.clearAllMocks();
  });

  test("renders loading state then empty state when zero problems solved", async () => {
    API.get.mockResolvedValueOnce({
      data: {
        start_date: "2026-12-14",
        end_date: "2026-12-20",
        today_date: "2026-12-20",
        timezone: "Asia/Kolkata",
        total_solved: 0,
        active_days: 0,
        earliest_recorded_date: null,
        can_go_forward: false,
        sync_warning: null,
        days: [
          {
            date: "2026-12-20",
            count: 0,
            easy: 0,
            medium: 0,
            hard: 0,
            unknown: 0,
            completed: false,
            data_status: "unavailable",
            level: 0,
          },
        ],
      },
    });

    render(<ActivityHeatmap />);
    expect(
      screen.getByText(/Loading 12-month contribution grid/i)
    ).toBeInTheDocument();

    await waitFor(() => {
      expect(
        screen.getByText(/No accepted submissions recorded in this window yet/i)
      ).toBeInTheDocument();
    });
  });

  test("renders error state when API fails", async () => {
    API.get.mockRejectedValueOnce({
      response: { data: { detail: "Backend unavailable" } },
    });

    render(<ActivityHeatmap />);

    await waitFor(() => {
      expect(screen.getByText(/Backend unavailable/i)).toBeInTheDocument();
    });
    expect(screen.getByRole("button", { name: /Retry/i })).toBeInTheDocument();
  });

  test("distinguishes unavailable dates, recorded zero days, and completed days on click", async () => {
    API.get.mockResolvedValueOnce({
      data: {
        start_date: "2026-12-11",
        end_date: "2026-12-13",
        today_date: "2026-12-20",
        timezone: "Asia/Kolkata",
        total_solved: 3,
        active_days: 1,
        earliest_recorded_date: "2026-12-12",
        can_go_forward: false,
        sync_warning: null,
        days: [
          {
            date: "2026-12-11",
            count: 0,
            easy: 0,
            medium: 0,
            hard: 0,
            unknown: 0,
            completed: false,
            data_status: "unavailable",
            level: 0,
          },
          {
            date: "2026-12-12",
            count: 3,
            easy: 1,
            medium: 2,
            hard: 0,
            unknown: 0,
            completed: true,
            data_status: "recorded",
            level: 2,
          },
          {
            date: "2026-12-13",
            count: 0,
            easy: 0,
            medium: 0,
            hard: 0,
            unknown: 0,
            completed: false,
            data_status: "recorded",
            level: 0,
          },
        ],
      },
    });

    render(<ActivityHeatmap />);

    const unavailableCell = await screen.findByRole("button", {
      name: /2026-12-11: No submission records available/i,
    });
    fireEvent.click(unavailableCell);
    expect(
      screen.getByText(/2026-12-11 — No submission records available/i)
    ).toBeInTheDocument();

    const zeroCell = screen.getByRole("button", {
      name: /2026-12-13: 0 problems solved, No activity/i,
    });
    fireEvent.click(zeroCell);
    expect(
      screen.getByText(/2026-12-13 — 0 problems solved — No activity/i)
    ).toBeInTheDocument();

    const activeCell = screen.getByRole("button", {
      name: /2026-12-12: 3 problems solved, Completed/i,
    });
    fireEvent.click(activeCell);
    expect(
      screen.getByText(/2026-12-12 — 3 problems solved — Completed \(E:1 M:2 H:0\)/i)
    ).toBeInTheDocument();
  });
});
