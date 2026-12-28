/**
 * Shared Phase 3 TypeScript contracts for Admin Overview, Sources, Allowlist & PDF Documents.
 */

import type { AuditLogItem } from "./auth";
import type { SchemeDomain } from "./schemes";

export type OfficialDomainStatus = "allowlisted_official" | "unlisted_domain";
export type SourceVerificationStatus =
  | "pending_review"
  | "verified"
  | "rejected"
  | "needs_reverification"
  | "expired";
export type DocumentProcessingStatus = "pending" | "extracted" | "needs_ocr" | "failed";

export interface AllowlistEntry {
  id: string;
  hostname: string;
  organization_name: string;
  jurisdiction: string;
  domains: string[];
  trust_tier: string;
  is_active: boolean;
  notes: string;
  last_verified_at: string | null;
}

export interface SourceRecord {
  id: string;
  source_url: string;
  source_hostname: string;
  source_organization: string;
  domain: SchemeDomain;
  state_code: string;
  official_domain_status: OfficialDomainStatus;
  publication_date: string | null;
  retrieval_date: string;
  last_verified_at: string | null;
  reviewer_id: string | null;
  document_version: string;
  content_hash: string;
  verification_status: SourceVerificationStatus;
  notes: string | null;
  created_at: string;
}

export interface DocumentRecord {
  id: string;
  title: string;
  original_filename: string;
  domain: SchemeDomain;
  state_code: string;
  source_url: string | null;
  source_organization: string;
  official_domain_status: OfficialDomainStatus;
  document_version: string;
  content_hash: string;
  file_size_bytes: number;
  page_count: number;
  char_count: number;
  processing_status: DocumentProcessingStatus;
  processing_error: string | null;
  verification_status: SourceVerificationStatus;
  extracted_text_preview: string | null;
  last_verified_at: string | null;
  created_at: string;
}

export interface AdminOverviewStats {
  total_schemes: number;
  draft_schemes: number;
  pending_reviews: number;
  verified_schemes: number;
  published_schemes: number;
  expired_schemes: number;
  rejected_schemes: number;
  withdrawn_schemes: number;
  needs_reverification_schemes: number;
  sample_schemes: number;
  total_users: number;
  active_users: number;
  content_managers: number;
  admins: number;
  total_sources: number;
  verified_sources: number;
  allowlisted_domains: number;
  total_documents: number;
  extracted_documents: number;
  needs_ocr_documents: number;
  verified_documents: number;
  recent_audit_logs: AuditLogItem[];
}
