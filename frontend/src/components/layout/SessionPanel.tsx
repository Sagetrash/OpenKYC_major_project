import type { ReactNode } from 'react';
import { Lock } from 'lucide-react';
import type { SessionDetail } from '../../types';
import { Badge, Card, CardBody, CardHeader } from '../ui';
import type { Tone } from '../ui';

const pct = (v: number | null | undefined): string => (v == null ? '' : `${Math.round(v * (v <= 1 ? 100 : 1))}%`);

function Row({ label, children }: { label: string; children: ReactNode | null }) {
  return (
    <div className="flex items-center justify-between gap-3 py-2 text-xs">
      <dt className="text-ink-muted">{label}</dt>
      <dd className="flex items-center gap-2 text-right text-ink">
        {children ?? <span className="text-ink-faint">Pending</span>}
      </dd>
    </div>
  );
}

function MatchBadge({ match }: { match: boolean | null }) {
  if (match == null) return null;
  return <Badge tone={match ? 'success' : 'danger'}>{match ? 'Match' : 'No match'}</Badge>;
}

const decisionTone: Record<string, Tone> = { approved: 'success', manual_review: 'warning', rejected: 'danger' };
const decisionLabel: Record<string, string> = { approved: 'Approved', manual_review: 'Manual review', rejected: 'Rejected' };

export function SessionPanel({ detail }: { detail: SessionDetail | null }) {
  const d = detail;
  const doc = d?.document_type
    ? `${d.document_type}${d.issuing_country ? ` · ${d.issuing_country}` : ''}`
    : null;
  return (
    <div className="space-y-3">
      <Card>
        <CardHeader title="Live session" description="Signals collected so far" />
        <CardBody className="py-1">
          <dl className="tabular divide-y divide-line">
            <Row label="Document">
              {doc && (
                <>
                  <span className="truncate">{doc}</span>
                  {d?.document_confidence != null && <span className="text-ink-muted">{pct(d.document_confidence)}</span>}
                </>
              )}
            </Row>
            <Row label="Face match">
              {d?.face_similarity != null && (
                <>
                  <span>{pct(d.face_similarity)}</span>
                  <MatchBadge match={d.face_match} />
                </>
              )}
            </Row>
            <Row label="Voice">
              {d?.voice_similarity != null && (
                <>
                  <span>{pct(d.voice_similarity)}</span>
                  <MatchBadge match={d.voice_match} />
                </>
              )}
            </Row>
            <Row label="AI call">{d?.call_score != null && <span>{pct(d.call_score)}</span>}</Row>
            <Row label="Decision">
              {d?.decision && (
                <Badge tone={decisionTone[d.decision] ?? 'neutral'} dot>
                  {decisionLabel[d.decision] ?? d.decision}
                </Badge>
              )}
            </Row>
          </dl>
        </CardBody>
      </Card>
      <p className="flex items-center gap-2 px-1 text-xs text-ink-faint">
        <Lock aria-hidden className="size-3.5 shrink-0" />
        Raw images &amp; audio are never stored
      </p>
    </div>
  );
}
