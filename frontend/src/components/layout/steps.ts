import { Camera, FileText, Mic, Phone, ShieldCheck } from 'lucide-react';
import type { LucideIcon } from 'lucide-react';
import type { StepId } from '../../types';

export interface StepMeta {
  id: StepId;
  label: string;
  short: string;
  description: string;
  Icon: LucideIcon;
}

export const STEPS: StepMeta[] = [
  { id: 'document', label: 'Document', short: 'Document', description: 'Upload a government-issued ID', Icon: FileText },
  { id: 'selfie', label: 'Selfie & face match', short: 'Selfie', description: 'Compare your face to the ID portrait', Icon: Camera },
  { id: 'voice', label: 'Voice enrollment', short: 'Voice', description: 'Record a short voice sample', Icon: Mic },
  { id: 'call', label: 'AI verification call', short: 'Call', description: 'A brief conversation with our agent', Icon: Phone },
  { id: 'result', label: 'Decision', short: 'Decision', description: 'Combined score and outcome', Icon: ShieldCheck },
];
