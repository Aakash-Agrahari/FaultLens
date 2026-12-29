import api from "@/lib/api";
import type {
  Incident,
  IncidentCreateRequest,
  IncidentUpdateRequest,
} from "@/types/api";

export const incidentsService = {
  async getAll(): Promise<Incident[]> {
    const response = await api.get<Incident[]>("/incidents/");

    return response.data;
  },

  async getById(id: string): Promise<Incident> {
    const response = await api.get<Incident>(
      `/incidents/${id}`,
    );

    return response.data;
  },

  async create(data: IncidentCreateRequest): Promise<Incident> {
    const response = await api.post<Incident>(
      "/incidents/",
      data,
    );

    return response.data;
  },

  async update(
    id: string,
    data: IncidentUpdateRequest,
  ): Promise<Incident> {
    const response = await api.patch<Incident>(
      `/incidents/${id}`,
      data,
    );

    return response.data;
  },

  async delete(id: string): Promise<void> {
    await api.delete(`/incidents/${id}`);
  },
};