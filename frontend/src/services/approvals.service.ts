import api from "@/lib/api";
import type {
  ApprovalDecisionRequest,
  ApprovalRequest,
} from "@/types/api";

export const approvalsService = {
  async getPending(): Promise<ApprovalRequest[]> {
    const response = await api.get<ApprovalRequest[]>("/approvals");
    return response.data;
  },

  async getById(id: string): Promise<ApprovalRequest> {
    const response = await api.get<ApprovalRequest>(`/approvals/${id}`);
    return response.data;
  },

  async approve(
    id: string,
    data: ApprovalDecisionRequest = {},
  ): Promise<ApprovalRequest> {
    const response = await api.post<ApprovalRequest>(
      `/approvals/${id}/approve`,
      data,
    );
    return response.data;
  },

  async reject(
    id: string,
    data: ApprovalDecisionRequest = {},
  ): Promise<ApprovalRequest> {
    const response = await api.post<ApprovalRequest>(
      `/approvals/${id}/reject`,
      data,
    );
    return response.data;
  },

  async resumeCheckpoint(checkpointId: string) {
    const response = await api.post(
      `/approvals/checkpoints/${checkpointId}/resume`,
    );
    return response.data;
  },
};