import { render, screen } from "@testing-library/react";
import App from "./App";

test("renders StreakForge hero heading", () => {
  render(<App />);
  const headingElement = screen.getByText(
    /Keep your daily LeetCode streak alive\./i
  );
  expect(headingElement).toBeInTheDocument();
});
