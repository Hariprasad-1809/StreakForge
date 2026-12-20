import { render, screen, waitFor } from "@testing-library/react";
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
});
