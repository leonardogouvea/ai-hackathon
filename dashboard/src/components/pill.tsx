type PillProps = {
  tone?: string;
  size?: "sm" | "md";
  children: React.ReactNode;
};

const pillSize: Record<NonNullable<PillProps["size"]>, string> = {
  sm: "px-2.5 py-0.5 text-[11px]",
  md: "px-3 py-0.5 text-xs",
};

/**
 * Shared shape for static status pills — the hero chip and notification
 * badges. Filled pastel background + a darker "-strong" text color, not an
 * outline — color is the signal, so it should read at a glance, not need a
 * squint at a thin border.
 */
export function Pill({ tone = "bg-rule/60 text-ink", size = "md", children }: PillProps) {
  return (
    <span className={`rounded-full font-sans font-medium ${pillSize[size]} ${tone}`}>
      {children}
    </span>
  );
}
