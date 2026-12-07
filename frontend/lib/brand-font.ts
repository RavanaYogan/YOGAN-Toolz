import { Fraunces } from "next/font/google";

/** The Dokumentz wordmark face: Fraunces at display size, soft and a little wonky. */
export const brandFont = Fraunces({
  subsets: ["latin"],
  axes: ["SOFT", "WONK", "opsz"],
  display: "swap",
});
