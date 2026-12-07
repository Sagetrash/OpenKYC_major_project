import { useCallback, useEffect, useRef, useState } from 'react';
import type { StepId, ExtractedDocumentData } from './types';
import { StepIndicator } from './components/StepIndicator';
import { DocumentStep } from './steps/DocumentStep';
import { SelfieStep } from './steps/SelfieStep';
import { VoiceStep } from './steps/VoiceStep';
import { CallStep } from './steps/CallStep';
import { ResultStep } from './steps/ResultStep';
import { createSession } from './lib/api';

function App() {
  const [currentStep, setCurrentStep] = useState<StepId>('document');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessionError, setSessionError] = useState<string | null>(null);
  const [docData, setDocData] = useState<ExtractedDocumentData | null>(null);
  const [idFile, setIdFile] = useState<File | null>(null);

  const startNewSession = useCallback(async () => {
    setSessionError(null);
    try {
      setSessionId(await createSession());
    } catch (err) {
      setSessionId(null);
      setSessionError(err instanceof Error ? err.message : 'Could not reach the verification server');
    }
  }, []);

  // Create the first session once (ref guard: StrictMode runs effects twice in dev).
  const didInit = useRef(false);
  useEffect(() => {
    if (didInit.current) return;
    didInit.current = true;
    createSession()
      .then(setSessionId)
      .catch((err: unknown) =>
        setSessionError(err instanceof Error ? err.message : 'Could not reach the verification server'),
      );
  }, []);

  const handleDocumentComplete = (data: ExtractedDocumentData, _portrait: string | null, file: File) => {
    setDocData(data);
    setIdFile(file);
    setCurrentStep('selfie');
  };

  const handleReset = () => {
    setCurrentStep('document');
    setDocData(null);
    setIdFile(null);
    void startNewSession();
  };

  const renderStep = () => {
    switch (currentStep) {
      case 'document':
        return <DocumentStep sessionId={sessionId} onComplete={handleDocumentComplete} />;
      case 'selfie':
        return <SelfieStep idFile={idFile} sessionId={sessionId} onComplete={() => setCurrentStep('voice')} />;
      case 'voice':
        return <VoiceStep sessionId={sessionId} onComplete={() => setCurrentStep('call')} />;
      case 'call':
        return <CallStep sessionId={sessionId} docData={docData} onComplete={() => setCurrentStep('result')} />;
      case 'result':
        return <ResultStep sessionId={sessionId} onReset={handleReset} />;
      default:
        return null;
    }
  };

  return (
    <div className="min-h-screen bg-slate-950 text-slate-200 font-sans selection:bg-indigo-500/30">
      <header className="border-b border-slate-800 bg-slate-900/50 backdrop-blur-md sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <img src="/favicon.svg" alt="KYC Logo" className="w-10 h-10" />
            <span className="font-bold text-xl tracking-tight text-white">
              OpenKYC <span className="text-indigo-400">Platform</span>
            </span>
          </div>
          {sessionId && (
            <span className="hidden sm:inline text-xs font-mono text-slate-500" title="Verification session ID">
              session {sessionId.slice(0, 8)}
            </span>
          )}
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {sessionError && (
          <div className="max-w-3xl mx-auto mb-6 rounded-xl border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300 flex items-center justify-between gap-4">
            <span>Verification server unavailable: {sessionError}</span>
            <button onClick={() => void startNewSession()} className="underline shrink-0">Retry</button>
          </div>
        )}
        <div className="mb-10 max-w-3xl mx-auto">
          <StepIndicator currentStep={currentStep} />
        </div>

        <div className="flex justify-center">
          {renderStep()}
        </div>
      </main>
    </div>
  );
}

export default App;
