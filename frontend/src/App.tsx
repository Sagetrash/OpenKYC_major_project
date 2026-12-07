import { useCallback, useEffect, useRef, useState } from 'react';
import type { StepId, ExtractedDocumentData } from './types';
import { DocumentStep } from './steps/DocumentStep';
import { SelfieStep } from './steps/SelfieStep';
import { VoiceStep } from './steps/VoiceStep';
import { CallStep } from './steps/CallStep';
import { ResultStep } from './steps/ResultStep';
import { createSession } from './lib/api';
import { useSessionDetail } from './lib/session';
import { AnimatePresence, motion, useReducedMotion } from 'motion/react';
import { AppShell, CompactProgress, InspectorDrawer, VerificationSidebar } from './components/layout';
import { Alert, Button } from './components/ui';
import { Landing } from './landing/Landing';
import { AdminDashboard } from './admin/AdminDashboard';

const isAdminHash = () => window.location.hash.startsWith('#/admin');

function App() {
  const [currentStep, setCurrentStep] = useState<StepId>('document');
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [sessionError, setSessionError] = useState<string | null>(null);
  const [docData, setDocData] = useState<ExtractedDocumentData | null>(null);
  const [idFile, setIdFile] = useState<File | null>(null);
  const [portrait, setPortrait] = useState<string | null>(null);
  const [phase, setPhase] = useState<'landing' | 'verify'>('landing');
  const [refreshKey, setRefreshKey] = useState(0);
  const [inspectorOpen, setInspectorOpen] = useState(false);
  const [isAdmin, setIsAdmin] = useState(isAdminHash);
  const reduceMotion = useReducedMotion();
  const { detail } = useSessionDetail(sessionId, refreshKey);

  useEffect(() => {
    const onHash = () => setIsAdmin(isAdminHash());
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);

  const goTo = (step: StepId) => {
    setCurrentStep(step);
    setRefreshKey((k) => k + 1);
  };
  const closeInspector = useCallback(() => setInspectorOpen(false), []);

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

  const handleDocumentComplete = (data: ExtractedDocumentData, portraitB64: string | null, file: File) => {
    setPortrait(portraitB64);
    setDocData(data);
    setIdFile(file);
    goTo('selfie');
  };

  const handleReset = () => {
    setCurrentStep('document');
    setPhase('landing');
    setRefreshKey((k) => k + 1);
    setDocData(null);
    setIdFile(null);
    setPortrait(null);
    void startNewSession();
  };

  const renderStep = () => {
    switch (currentStep) {
      case 'document':
        return <DocumentStep sessionId={sessionId} onComplete={handleDocumentComplete} />;
      case 'selfie':
        return <SelfieStep idFile={idFile} portrait={portrait} sessionId={sessionId} onComplete={() => goTo('voice')} />;
      case 'voice':
        return <VoiceStep sessionId={sessionId} onComplete={() => goTo('call')} />;
      case 'call':
        return <CallStep sessionId={sessionId} docData={docData} onComplete={() => goTo('result')} />;
      case 'result':
        return <ResultStep sessionId={sessionId} onReset={handleReset} />;
      default:
        return null;
    }
  };

  const starting = !sessionId && !sessionError;

  return (
    <>
      <AppShell
        sessionId={sessionId}
        view={isAdmin ? 'admin' : 'verify'}
        inspectorOpen={inspectorOpen}
        onToggleInspector={() => setInspectorOpen((o) => !o)}
        sidebar={phase === 'verify' ? <VerificationSidebar currentStep={currentStep} detail={detail} /> : undefined}
        mobileProgress={phase === 'verify' ? <CompactProgress currentStep={currentStep} /> : undefined}
      >
        {isAdmin ? (
          <AdminDashboard />
        ) : phase === 'landing' ? (
          <Landing
            onStart={() => setPhase('verify')}
            starting={starting}
            error={sessionError}
            onRetry={() => void startNewSession()}
          />
        ) : (
          <>
            {sessionError && (
              <Alert
                tone="danger"
                title="Verification server unavailable"
                className="mb-6"
                action={<Button size="sm" variant="secondary" onClick={() => void startNewSession()}>Retry</Button>}
              >
                {sessionError}
              </Alert>
            )}
            <AnimatePresence mode="wait" initial={false}>
              <motion.div
                key={currentStep}
                initial={{ opacity: 0, y: reduceMotion ? 0 : 8 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: reduceMotion ? 0 : -4 }}
                transition={{ duration: reduceMotion ? 0 : 0.18, ease: 'easeOut' }}
                className="flex justify-center"
              >
                {renderStep()}
              </motion.div>
            </AnimatePresence>
          </>
        )}
      </AppShell>
      <InspectorDrawer open={inspectorOpen && !isAdmin} onClose={closeInspector} sessionId={sessionId} detail={detail} />
    </>
  );
}

export default App;
