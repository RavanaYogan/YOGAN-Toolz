import BrandMark from "@/components/BrandMark";
import { brandFont } from "@/lib/brand-font";
import { SITE_NAME } from "@/lib/site";

const SIZES = {
  header: {
    gap: "gap-1.5 min-[360px]:gap-2 sm:gap-2.5",
    mark: "h-6 w-6 min-[360px]:h-7 min-[360px]:w-7 sm:h-9 sm:w-9",
    text: "text-[1.1rem] min-[360px]:text-[1.3rem] sm:text-[1.9rem]",
  },
  hero: {
    gap: "gap-3 sm:gap-4",
    mark: "h-14 w-14 sm:h-20 sm:w-20",
    text: "text-[2.15rem] min-[400px]:text-5xl sm:text-7xl",
  },
};

/** The YOGAN-Toolz logo: the mark beside the name, set in the brand face. */
export default function Wordmark({ size }: { size: keyof typeof SIZES }) {
  const style = SIZES[size];
  return (
    <span className={`inline-flex items-center ${style.gap}`}>
      <BrandMark className={`${style.mark} shrink-0 drop-shadow-sm`} />
      <span
        className={`${brandFont.className} ${style.text} brand-wordmark whitespace-nowrap leading-none`}
      >
        {SITE_NAME}
      </span>
    </span>
  );
}
