import { serveStatic } from "@hono/bun";
import { type Context, Hono } from "hono";
import { bodyLimit } from "hono/body-limit";
import { proxy } from "hono/proxy";
import { secureHeaders } from "hono/secure-headers";

/** Serves the page, and passes its requests on to the API */
export function createApp(apiUrl: string, apiKey: string) {
  const app = new Hono();

  app.use(
    secureHeaders({
      // The page can only load its own files, and only send data to this server
      contentSecurityPolicy: {
        defaultSrc: ["'none'"],
        scriptSrc: ["'self'"],
        styleSrc: ["'self'"],
        imgSrc: ["'self'", "data:"],
        connectSrc: ["'self'"],
        baseUri: ["'none'"],
        formAction: ["'none'"],
        frameAncestors: ["'none'"],
        requireTrustedTypesFor: ["'script'"],
      },
      // Not for subdomains, because this server does not know them
      strictTransportSecurity: "max-age=15552000",
    }),
  );

  // The browser never gets the API key
  const forward = async (c: Context) => {
    try {
      return await proxy(apiUrl + c.req.path, {
        raw: c.req.raw,
        headers: { "Content-Type": c.req.header("Content-Type"), "X-API-Key": apiKey },
        // Bun closes the connection to the browser after 10 seconds without data
        signal: AbortSignal.timeout(8_000),
      });
    } catch (error) {
      console.error(`${c.req.path}: ${error}`);
      return c.json({ detail: "The API does not answer. Please try again later." }, 502);
    }
  };
  const limit = bodyLimit({
    maxSize: 10_000,
    onError: (c) => c.json({ detail: "The message is too long" }, 413),
  });
  app.get("/api/public-key", forward);
  app.post("/api/records", limit, forward);
  app.post("/api/records/search", limit, forward);

  app.get("/health", (c) => c.json({ status: "ok" }));
  app.use(serveStatic({ root: "dist" }));
  return app;
}
