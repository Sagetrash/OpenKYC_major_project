export interface ExtractedDocumentData {
  document_type: string;
  full_name: string;
  dob: string;
  document_number: string;
  expiry_date: string;
  issuing_country: string;
  confidence_score: number;
}

export interface DocumentUploadResponse {
  success: boolean;
  data: ExtractedDocumentData | null;
  portrait_base64: string | null;
  error: string | null;
}

export interface FaceVerifyResponse {
  match: boolean | null;
  similarity: number;
  error: string | null;
}

export interface VoiceVerifyResponse {
  match: boolean | null;
  similarity: number;
  error: string | null;
}
export type StepId = 'document' | 'selfie' | 'voice' | 'call' | 'result';

export interface KYCSession {
  documentScore: number;
  faceScore: number;
  voiceScore: number;
  callScore: number;
  totalScore: number;
}

// ---- Verification session (mirrors backend models/session.py SessionDetail) ----
export type Decision = 'approved' | 'manual_review' | 'rejected';

export interface AuditEvent {
  id: number;
  created_at: string;
  event_type: string;
  detail: Record<string, unknown> | null;
}

export interface SessionDetail {
  id: string;
  created_at: string;
  updated_at: string;
  status: 'in_progress' | Decision;
  document_type: string | null;
  issuing_country: string | null;
  document_confidence: number | null;
  document_fields_found: number | null;
  document_expired: boolean | null;
  portrait_found: boolean | null;
  face_similarity: number | null;
  face_match: boolean | null;
  liveness_score: number | null;
  liveness_passed: boolean | null;
  voice_similarity: number | null;
  voice_match: boolean | null;
  call_score: number | null;
  call_voice_similarity: number | null;
  call_summary: Record<string, unknown> | null;
  final_score: number | null;
  decision: Decision | null;
  decision_reasons: string[] | null;
  score_breakdown: Record<string, unknown> | null;
  finalized_at: string | null;
  events: AuditEvent[];
}
