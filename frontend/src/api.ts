import { z } from "zod";
import {
  planSchema,
  pointSchema,
  scenarioSchema,
  searchPathSchema,
  type OptimizationSettings,
} from "./types";
async function request<T>(
  url: string,
  schema: z.ZodType<T>,
  options?: RequestInit,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(url, options);
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError")
      throw error;
    throw new Error(
      "Cannot reach the planning service. Start the backend on port 8000, then retry.",
    );
  }
  const data = await response.json().catch(() => {
    throw new Error("Planning service returned an unreadable response.");
  });
  if (!response.ok)
    throw new Error(
      typeof data.detail === "string"
        ? data.detail
        : `Request rejected (${response.status}). Check the rig coordinates and retry.`,
    );
  const parsed = schema.safeParse(data);
  if (!parsed.success)
    throw new Error(
      "Planning service returned an unexpected schema. Check that frontend and backend versions match.",
    );
  return parsed.data;
}
export const getScenario = (signal: AbortSignal, kind = "generated") =>
  request(`/api/v1/scenarios/${kind}`, scenarioSchema, {
    signal,
    cache: "no-store",
  });
export const getPlan = (
  scenarioId: string,
  rig: z.infer<typeof pointSchema>,
  signal: AbortSignal,
) =>
  request("/api/v1/plans", planSchema, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ scenarioId, rig }),
    signal,
  });

const progressSchema = z.object({
  type: z.literal("progress"),
  checked: z.number(),
  feasible: z.number(),
  phase: z.string(),
  candidates: z.array(searchPathSchema),
  paths: z.array(
    z.object({
      category: z.enum(["simple", "lowestCost", "maxContact"]),
      id: z.string(),
      points: z.array(pointSchema),
    }),
  ),
});
export type PlanProgress = z.infer<typeof progressSchema>;
export async function streamPlan(
  scenarioId: string,
  rig: z.infer<typeof pointSchema>,
  signal: AbortSignal,
  onProgress: (progress: PlanProgress) => void,
  settings?: OptimizationSettings,
) {
  const response = await fetch("/api/v1/plans", {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Accept: "application/x-ndjson",
    },
    body: JSON.stringify({ scenarioId, rig, settings }),
    signal,
  });
  if (!response.ok) {
    const error = await response.json().catch(() => ({}));
    throw new Error(
      typeof error.detail === "string"
        ? error.detail
        : "Could not start route generation.",
    );
  }
  if (!response.body) throw new Error("The planning stream is unavailable.");
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let pending = "";
  let result: z.infer<typeof planSchema> | undefined;
  try {
    while (true) {
      const { value, done } = await reader.read();
      pending += decoder.decode(value, { stream: !done });
      const lines = pending.split("\n");
      pending = lines.pop()!;
      for (const line of lines) {
        if (!line.trim()) continue;
        const message = JSON.parse(line);
        if (message.type === "error") throw new Error(message.message);
        if (message.type === "result") {
          result = planSchema.parse(message.plan);
          continue;
        }
        onProgress(progressSchema.parse(message));
      }
      if (done && result) return result;
      if (done)
        throw new Error(
          "Route generation ended before completion. Please retry.",
        );
    }
  } finally {
    await reader.cancel();
    reader.releaseLock();
  }
}
