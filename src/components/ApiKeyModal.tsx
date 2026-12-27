import { useEffect, useState, type FormEvent } from 'react';
import { getStoredApiKey, onAuthRequired, setStoredApiKey } from '../services/apiClient';

interface ApiKeyModalProps {
  open?: boolean;
  onClose?: () => void;
  onSaved?: () => void;
}

export function ApiKeyModal({ open: controlledOpen, onClose, onSaved }: ApiKeyModalProps) {
  const [internalOpen, setInternalOpen] = useState(false);
  const [keyInput, setKeyInput] = useState(() => getStoredApiKey());

  const isOpen = controlledOpen ?? internalOpen;

  useEffect(() => {
    return onAuthRequired(() => {
      setKeyInput(getStoredApiKey());
      setInternalOpen(true);
    });
  }, []);

  useEffect(() => {
    if (!isOpen) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        setInternalOpen(false);
        onClose?.();
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    setStoredApiKey(keyInput);
    setInternalOpen(false);
    onClose?.();
    onSaved?.();
  };

  const handleClose = () => {
    setInternalOpen(false);
    onClose?.();
  };

  return (
    <div
      className="fixed inset-0 z-[9999] flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
      onClick={handleClose}
      role="dialog"
      aria-modal="true"
      aria-labelledby="api-key-modal-title"
    >
      <div
        className="w-full max-w-md rounded-2xl border border-white/15 bg-[#0d1629] p-6 text-slate-100 shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="mb-3 flex items-center justify-between">
          <h2 id="api-key-modal-title" className="text-base font-bold text-white">
            Operator API Key (Session Only)
          </h2>
          <button
            type="button"
            onClick={handleClose}
            className="rounded-lg px-2 py-1 text-sm text-slate-400 hover:bg-white/10 hover:text-white"
            aria-label="Close API Key dialog"
          >
            ✕
          </button>
        </div>
        <p className="mb-4 text-xs leading-relaxed text-slate-400">
          Enter your FALTU operator key. It is stored only in browser{' '}
          <code className="rounded bg-white/10 px-1 py-0.5 font-mono text-sky-300">sessionStorage</code>{' '}
          and sent as <code className="rounded bg-white/10 px-1 py-0.5 font-mono text-sky-300">X-Api-Key</code>.
        </p>
        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="faltu-operator-key-input" className="mb-1 block text-xs font-semibold text-slate-300">
              X-Api-Key
            </label>
            <input
              id="faltu-operator-key-input"
              type="password"
              value={keyInput}
              onChange={(e) => setKeyInput(e.target.value)}
              placeholder="Paste operator API key..."
              autoFocus
              className="w-full rounded-lg border border-white/15 bg-[#060912] px-3 py-2 font-mono text-sm text-white outline-none focus:border-indigo-500"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={handleClose}
              className="rounded-lg border border-white/15 px-4 py-2 text-xs font-semibold text-slate-300 hover:bg-white/10"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="rounded-lg bg-indigo-500 px-4 py-2 text-xs font-semibold text-white hover:bg-indigo-600"
            >
              Save for Session
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
