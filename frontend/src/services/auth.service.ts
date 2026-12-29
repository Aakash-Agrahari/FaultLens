import api from "@/lib/api";
import type {
  AuthTokenResponse,
  LoginRequest,
  RegisterRequest,
  User,
} from "@/types/api";

export const authService = {
  async login(data: LoginRequest): Promise<AuthTokenResponse> {
    const response = await api.post<AuthTokenResponse>(
      "/auth/login",
      data,
    );

    sessionStorage.setItem(
      "faultlens_access_token",
      response.data.access_token,
    );

    return response.data;
  },

  async register(data: RegisterRequest): Promise<User> {
    const response = await api.post<User>(
      "/auth/register",
      data,
    );

    return response.data;
  },

  async getCurrentUser(): Promise<User> {
    const response = await api.get<User>("/auth/me");

    return response.data;
  },

  logout(): void {
    sessionStorage.removeItem("faultlens_access_token");
  },
};