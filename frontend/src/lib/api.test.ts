import { afterEach, describe, expect, it, vi } from "vitest";
import { ApiError, api } from "./api";

function mockFetch(status: number, body: unknown) {
  const response = {
    ok: status >= 200 && status < 300,
    status,
    statusText: String(status),
    json: async () => body,
  } as Response;
  vi.stubGlobal("fetch", vi.fn(async () => response));
}

afterEach(() => vi.unstubAllGlobals());

describe("api client", () => {
  it("returns parsed JSON on success", async () => {
    mockFetch(200, { status: "ok" });
    const result = await api.queues();
    expect(result).toEqual({ status: "ok" });
  });

  it("throws a typed ApiError with the backend error envelope", async () => {
    mockFetch(404, { error: { code: "not_found", message: "Zone 'XX' not found" } });
    try {
      await api.heatmap();
      expect.unreachable("should have thrown");
    } catch (err) {
      expect(err).toBeInstanceOf(ApiError);
      const apiErr = err as ApiError;
      expect(apiErr.status).toBe(404);
      expect(apiErr.code).toBe("not_found");
      expect(apiErr.message).toContain("Zone 'XX'");
    }
  });

  it("sends the transit origin in the request body", async () => {
    mockFetch(200, { origin: "Zócalo", steps: [] });
    await api.transit("Zócalo");
    const fetchMock = fetch as unknown as ReturnType<typeof vi.fn>;
    const [url, init] = fetchMock.mock.calls[0];
    expect(String(url)).toContain("/api/v1/navigation/transit");
    expect(JSON.parse((init as RequestInit).body as string)).toEqual({ origin: "Zócalo" });
  });
});
