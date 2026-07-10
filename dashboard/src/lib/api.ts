import { DEMO_ELDERLY_PROFILE } from "@/lib/scenarios";

export async function startReplay(scenario: "real_fall" | "false_positive"): Promise<void> {
  const res = await fetch(`${process.env.NEXT_PUBLIC_API_URL}/stream/start`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      mode: "replay",
      scenario,
      elderly_profile: DEMO_ELDERLY_PROFILE,
    }),
  });
  if (!res.ok) {
    throw new Error(`stream/start failed: ${res.status}`);
  }
}
