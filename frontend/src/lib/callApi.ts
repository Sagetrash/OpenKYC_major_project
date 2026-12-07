import { apiFetch } from './api';

export interface CallQuestionDTO {
  id: string;
  text: string;
}
export interface CallStartResponse {
  greeting: string;
  questions: CallQuestionDTO[];
}
export interface CallAnswerResponse {
  question_id: string;
  correct: boolean;
  voice_similarity: number | null;
  voice_match: boolean | null;
  feedback: string;
  heard: string | null;
  transcript_source: 'typed' | 'server' | 'browser' | null;
}
export interface CallQuestionResult {
  id: string;
  text: string;
  kind: string;
  correct: boolean;
  voice_similarity: number | null;
}
export interface CallCompleteResponse {
  total: number;
  answered: number;
  correct: number;
  questions: CallQuestionResult[];
  call_score: number;
  call_voice_similarity: number | null;
}

const json = (body: unknown): RequestInit => ({
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify(body),
});

export const startCall = (sessionId: string) =>
  apiFetch<CallStartResponse>('/api/v1/call/start', json({ session_id: sessionId }));

export function submitAnswer(
  sessionId: string,
  questionId: string,
  transcript: string,
  audio: Blob | null,
  typedAnswer = '',
): Promise<CallAnswerResponse> {
  const fd = new FormData();
  fd.append('session_id', sessionId);
  fd.append('question_id', questionId);
  fd.append('transcript', transcript); // browser live caption, fallback only
  fd.append('typed_answer', typedAnswer);
  if (audio) fd.append('audio', audio, 'answer.wav');
  return apiFetch<CallAnswerResponse>('/api/v1/call/answer', { method: 'POST', body: fd });
}

export const completeCall = (sessionId: string) =>
  apiFetch<CallCompleteResponse>('/api/v1/call/complete', json({ session_id: sessionId }));
