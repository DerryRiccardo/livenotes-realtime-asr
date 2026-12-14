/** Bentuk respons standar server (lihat server/utils/response.py). */
export interface IApiResponse<T = unknown> {
  success: boolean;
  message: string;
  data: T;
}

export interface IApiError {
  success: false;
  message: string;
  error: { code: string; details: unknown };
}
