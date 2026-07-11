import { apiClient } from "./api-client";

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  return apiClient<T>(path, init);
}
