import { z } from "zod";
import type { paths } from "./schema.generated";

type JsonBody<T extends { requestBody: { content: { "application/json": unknown } } }> =
  T["requestBody"]["content"]["application/json"];

export type LoginInput = JsonBody<paths["/api/v1/auth/login"]["post"]>;
export type RegisterInput = JsonBody<paths["/api/v1/auth/register"]["post"]>;
export type PublicAccount = paths["/api/v1/auth/me"]["get"]["responses"][200]["content"]["application/json"];

const accountSchema = z.object({
  id: z.number().int(),
  name: z.string(),
  email: z.string(),
});
const errorSchema = z.object({
  code: z.string(),
  message: z.string(),
  fields: z.record(z.string(), z.string()).optional(),
});

export class AuthApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly fields?: Record<string, string>,
  ) {
    super(message);
    this.name = "AuthApiError";
  }
}

// The production proxy serves the API under the same origin (ADR-0008).
// Local Compose exposes FastAPI on port 8000 and web on port 3000.
function apiOrigin(): string {
  const explicit = process.env.NEXT_PUBLIC_API_ORIGIN;
  if (explicit) return explicit.replace(/\/+$/, "");
  if (
    window.location.protocol === "http:" &&
    ["localhost", "127.0.0.1"].includes(window.location.hostname)
  ) {
    return `http://${window.location.hostname}:8000`;
  }
  return "";
}

async function request<T>(
  path: keyof paths,
  method: "GET" | "POST",
  expectedStatus: number,
  parse: (response: Response) => T | Promise<T>,
  body?: LoginInput | RegisterInput,
  signal?: AbortSignal,
): Promise<T> {
  const controller = new AbortController();
  const cancel = () => controller.abort();
  signal?.addEventListener("abort", cancel, { once: true });
  if (signal?.aborted) cancel();
  const timeout = window.setTimeout(cancel, 15_000);
  try {
    const response = await fetch(`${apiOrigin()}${path}`, {
      method,
      credentials: "include",
      cache: "no-store",
      redirect: "error",
      headers: {
        Accept: "application/json",
        ...(body ? { "Content-Type": "application/json" } : {}),
      },
      body: body ? JSON.stringify(body) : undefined,
      signal: controller.signal,
    });
    if (response.ok) {
      expectStatus(response, expectedStatus);
      return await parse(response);
    }
    const parsed = errorSchema.safeParse(await jsonOrNull(response));
    if (response.status < 500 && parsed.success) {
      throw new AuthApiError(response.status, parsed.data.message, parsed.data.fields);
    }
    if (response.status === 401) throw new AuthApiError(401, "Credenciais inválidas.");
    if (response.status === 409) throw new AuthApiError(409, "Este e-mail já está cadastrado.");
    if (response.status === 422) throw new AuthApiError(422, "Confira os dados informados.");
    if (response.status >= 500) {
      throw new AuthApiError(response.status, "O serviço está temporariamente indisponível. Tente novamente.");
    }
    throw new AuthApiError(response.status, "Não foi possível concluir a solicitação. Tente novamente.");
  } catch (error) {
    if (signal?.aborted || error instanceof AuthApiError) throw error;
    if (controller.signal.aborted) {
      throw new AuthApiError(0, "A solicitação demorou mais que o esperado. Tente novamente.");
    }
    throw new AuthApiError(0, "Não foi possível conectar ao serviço. Verifique a conexão e tente novamente.");
  } finally {
    window.clearTimeout(timeout);
    signal?.removeEventListener("abort", cancel);
  }
}

function expectStatus(response: Response, status: number) {
  if (response.status !== status) {
    throw new AuthApiError(response.status, "O serviço retornou uma resposta inesperada. Tente novamente.");
  }
}
async function jsonOrNull(response: Response): Promise<unknown> {
  try {
    return await response.json();
  } catch (error) {
    if (error instanceof SyntaxError) return null;
    throw error;
  }
}
async function accountFrom(response: Response): Promise<PublicAccount> {
  const parsed = accountSchema.safeParse(await jsonOrNull(response));
  if (!parsed.success) throw new AuthApiError(response.status, "Não foi possível obter os dados da conta. Tente novamente.");
  return parsed.data;
}

export const authApi = {
  async register(input: RegisterInput, signal?: AbortSignal): Promise<PublicAccount> {
    return request("/api/v1/auth/register", "POST", 201, accountFrom, input, signal);
  },
  async login(input: LoginInput, signal?: AbortSignal): Promise<void> {
    await request("/api/v1/auth/login", "POST", 204, () => undefined, input, signal);
  },
  async me(signal?: AbortSignal): Promise<PublicAccount> {
    return request("/api/v1/auth/me", "GET", 200, accountFrom, undefined, signal);
  },
  async logout(signal?: AbortSignal): Promise<void> {
    await request("/api/v1/auth/logout", "POST", 204, () => undefined, undefined, signal);
  },
};
