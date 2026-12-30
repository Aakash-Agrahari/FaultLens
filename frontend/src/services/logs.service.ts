import api from "@/lib/api";
import type {
  LogEntry,
  LogSummary,
  LogUploadResponse,
} from "@/types/api";

export const logsService = {
  async getAll(incidentId: string): Promise<LogEntry[]> {
    const response = await api.get<LogEntry[]>(
      `/incidents/${incidentId}/logs`,
    );

    return response.data;
  },

  async getSummary(incidentId: string): Promise<LogSummary> {
    const response = await api.get<LogSummary>(
      `/incidents/${incidentId}/logs/summary`,
    );

    return response.data;
  },

  async upload(
    incidentId: string,
    file: File,
  ): Promise<LogUploadResponse> {
    const formData = new FormData();
    formData.append("file", file);

    const response = await api.post<LogUploadResponse>(
      `/incidents/${incidentId}/logs`,
      formData,
      {
        headers: {
          "Content-Type": "multipart/form-data",
        },
      },
    );

    return response.data;
  },
};