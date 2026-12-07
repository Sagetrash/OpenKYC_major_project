import React, { useState, useRef } from 'react';
import type { DocumentUploadResponse, ExtractedDocumentData } from '../types';
import { apiUrl } from '../lib/api';
import { ArrowRight, Calendar, FileText, Globe, Hash, RefreshCw, TriangleAlert, User } from 'lucide-react';
import { FieldBadge } from '../components/FieldBadge';
import { DropZone } from '../components/doc/DropZone';
import { ScanFrame } from '../components/doc/ScanFrame';
import { Alert, Badge, Button, Card, CardBody, ProgressBar, SectionTitle } from '../components/ui';

interface DocumentStepProps {
  sessionId: string | null;
  onComplete: (data: ExtractedDocumentData, portrait: string | null, file: File) => void;
}

export const DocumentStep: React.FC<DocumentStepProps> = ({ sessionId, onComplete }) => {
  const [dragOver, setDragOver] = useState(false);
  const [imagePreview, setImagePreview] = useState<string | null>(null);
  const [isProcessing, setIsProcessing] = useState(false);
  const [result, setResult] = useState<{ data: ExtractedDocumentData; portrait_base64: string | null } | null>(null);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  
  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
  };

  const processFile = (file: File) => {
    if (!file.type.startsWith('image/')) {
      setError('Please upload an image file.');
      return;
    }
    setError(null);
    setResult(null);
    setSelectedFile(file);
    
    const reader = new FileReader();
    reader.onload = (e) => {
      setImagePreview(e.target?.result as string);
    };
    
    reader.readAsDataURL(file);
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    if (e.dataTransfer.files && e.dataTransfer.files.length > 0) {
      processFile(e.dataTransfer.files[0]);
    }
  };

  const handleFileSelect = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      processFile(e.target.files[0]);
    }
  };

  const handleProcessDocument = async () => {
    if (!selectedFile) return;
    
    setIsProcessing(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      if (sessionId) formData.append('session_id', sessionId);
      
      const response = await fetch(apiUrl('/api/v1/documents/upload'), {
        method: 'POST',
        body: formData,
      });
      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(errorData.detail || 'Upload failed.');
      }

      const data: DocumentUploadResponse = await response.json();

      if (!data.success || !data.data) {
        throw new Error(data.error || "Document Processing failed.");
      }

      setResult({
        data: data.data,
        portrait_base64: data.portrait_base64,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'unexpected error occured');
    } finally {
      setIsProcessing(false);
    }
  };

  const isExpired = (() => {
    const m = result?.data.expiry_date?.match(/^(\d{2})-(\d{2})-(\d{4})$/);
    if (!m) return false;
    const d = new Date(Number(m[3]), Number(m[2]) - 1, Number(m[1]), 23, 59, 59);
    return d.getTime() < new Date().getTime();
  })();

  const confidence = result ? Math.round(result.data.confidence_score * 100) : 0;
  const confTone = confidence >= 75 ? 'success' : confidence >= 50 ? 'warning' : 'danger';

  const portraitInset = result ? (
    result.portrait_base64 ? (
      <figure className="w-20 overflow-hidden rounded-lg border border-line bg-surface shadow-lg shadow-black/40">
        <img src={`data:image/jpeg;base64,${result.portrait_base64}`} alt="Detected portrait" className="aspect-[3/4] w-full object-cover" />
        <figcaption className="bg-surface px-1.5 py-1 text-center text-[10px] leading-3 text-ink-muted">Detected portrait</figcaption>
      </figure>
    ) : (
      <Badge tone="warning" className="bg-surface/90">
        <TriangleAlert className="size-3" /> No portrait found
      </Badge>
    )
  ) : null;

  return (
    <div className="w-full space-y-6">
      <SectionTitle
        eyebrow="Step 1 of 5"
        title="Upload your ID document"
        description="Upload a clear photo of your passport, national ID or driver's licence. We extract the details and your portrait automatically."
      />

      <Card>
        <CardBody className="p-5">
          <input type="file" ref={fileInputRef} className="hidden" accept="image/*" onChange={handleFileSelect} disabled={isProcessing} />

          {!imagePreview ? (
            <DropZone
              dragOver={dragOver}
              onBrowse={() => fileInputRef.current?.click()}
              onDragOver={handleDragOver}
              onDragLeave={handleDragLeave}
              onDrop={handleDrop}
            />
          ) : result ? (
            <div className="grid gap-6 md:grid-cols-2">
              <ScanFrame src={imagePreview} inset={portraitInset} />
              <div className="min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="mr-auto text-sm font-semibold text-ink">Extracted details</h3>
                  <Badge tone="accent">
                    <FileText className="size-3" /> {result.data.document_type}
                  </Badge>
                  <Badge tone="neutral">
                    <Globe className="size-3" /> {result.data.issuing_country}
                  </Badge>
                  {isExpired && (
                    <Badge tone="danger" dot>
                      Expired
                    </Badge>
                  )}
                </div>
                <div className="mt-2 divide-y divide-line">
                  <FieldBadge label="Full name" value={result.data.full_name} icon={<User />} />
                  <FieldBadge label="Date of birth" value={result.data.dob} icon={<Calendar />} />
                  <FieldBadge label="Document number" value={result.data.document_number} icon={<Hash />} />
                  <FieldBadge label="Expiry date" value={result.data.expiry_date} icon={<Calendar />} />
                  <FieldBadge label="Issuing country" value={result.data.issuing_country} icon={<Globe />} />
                </div>
                <div className="mt-4 rounded-lg border border-line bg-surface-2/50 p-3">
                  <div className="mb-2 flex items-center justify-between text-sm">
                    <span className="text-ink-muted">OCR confidence</span>
                    <span className="tabular font-mono text-ink">{confidence}%</span>
                  </div>
                  <ProgressBar value={confidence} tone={confTone} label="OCR confidence" />
                </div>
              </div>
            </div>
          ) : (
            <ScanFrame src={imagePreview} processing={isProcessing} />
          )}
        </CardBody>
      </Card>

      {error && <Alert tone="danger">{error}</Alert>}

      <div className="flex items-center justify-between gap-3">
        <div>
          {imagePreview && (
            <Button variant="secondary" icon={<RefreshCw className="size-4" />} disabled={isProcessing} onClick={() => fileInputRef.current?.click()}>
              Choose another file
            </Button>
          )}
        </div>
        {result ? (
          <Button
            iconRight={<ArrowRight className="size-4" />}
            onClick={() => {
              if (selectedFile) onComplete(result.data, result.portrait_base64, selectedFile);
            }}
          >
            Continue to selfie
          </Button>
        ) : (
          <Button loading={isProcessing} disabled={!imagePreview} onClick={handleProcessDocument}>
            {isProcessing ? 'Processing' : 'Process document'}
          </Button>
        )}
      </div>
    </div>
  );
};
