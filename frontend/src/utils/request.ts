import axios from "axios";

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    return (
      (error.response?.data as { error?: { message?: string } } | undefined)?.error?.message ??
      error.message ??
      "Request failed."
    );
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "Request failed.";
}
