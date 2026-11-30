import {
  authenticatedRequest,
} from "@/services/authenticated-api";

export type IdentityStatus =
  | "not_enrolled"
  | "pending"
  | "verified"
  | "rejected";

export interface IdentityRecord {
  status: IdentityStatus;
  declared_name?: string;
  requested_at?: string;
  reviewed_at?: string | null;
}

export const identityService = {
  getStatus() {
    return authenticatedRequest<IdentityRecord>(
      "/identity/status"
    );
  },

  enroll(name: string, consent: boolean) {
    return authenticatedRequest<IdentityRecord>(
      "/identity/enroll",
      {
        method: "POST",
        body: JSON.stringify({
          declared_name: name,
          consent,
        }),
      }
    );
  },
};
