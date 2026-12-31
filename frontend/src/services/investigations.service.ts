import api from "@/lib/api";
import type {
  AIInvestigationHistoryResponse,
  AIInvestigationResponse,
  IncidentInvestigationResponse,
} from "@/types/api";

export const investigationsService = {
  async runStructured(incidentId: string): Promise<IncidentInvestigationResponse> {
    const response = await api.get<IncidentInvestigationResponse>(
      `/incidents/${incidentId}/investigation`,
    );

    return response.data;
  },

  async runAI(incidentId: string): Promise<AIInvestigationResponse> {
    const response = await api.post<AIInvestigationResponse>(
      `/incidents/${incidentId}/ai-investigation`,
    );

    return response.data;
  },

  async getHistory(
    incidentId: string,
  ): Promise<AIInvestigationHistoryResponse> {
    const response = await api.get<AIInvestigationHistoryResponse>(
      `/incidents/${incidentId}/ai-investigations`,
    );

    return response.data;
  },
};