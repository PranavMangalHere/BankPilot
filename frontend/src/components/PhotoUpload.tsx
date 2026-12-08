import { useRef, useState } from 'react';
import { useObjectUrl } from '../hooks/useObjectUrl';
import { ALLOWED_PHOTO_TYPES, MAX_PHOTO_BYTES } from '../services/api';

interface Props {
  value: File | null;
  onChange: (file: File | null) => void;
  /** Already-saved photo URL, shown when no new file is picked (edit mode). */
  existingUrl?: string | null;
}

/** Returns an error message, or null if the file is acceptable. */
function validatePhoto(file: File): string | null {
  if (!ALLOWED_PHOTO_TYPES.includes(file.type)) return 'Use a JPG, PNG or WebP image';
  if (file.size > MAX_PHOTO_BYTES) return 'Image must be 5 MB or smaller';
  return null;
}

export default function PhotoUpload({ value, onChange, existingUrl }: Props) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [error, setError] = useState<string | null>(null);

  const previewUrl = useObjectUrl(value);

  const handleFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const problem = validatePhoto(file);
    setError(problem);
    if (!problem) onChange(file);
    // Reset so picking the same file again still fires onChange.
    e.target.value = '';
  };

  const remove = () => {
    setError(null);
    onChange(null);
  };

  const shown = previewUrl ?? existingUrl ?? null;

  return (
    <div>
      <span className="block text-sm font-medium text-gray-700 mb-1">Profile photo (optional)</span>
      <div className="flex items-center gap-4">
        <div className="h-20 w-20 rounded-full bg-gray-100 border border-gray-300 overflow-hidden flex items-center justify-center text-gray-400 text-xs">
          {shown ? <img src={shown} alt="Profile preview" className="h-full w-full object-cover" /> : 'No photo'}
        </div>
        <div className="space-x-2">
          <button
            type="button"
            onClick={() => inputRef.current?.click()}
            className="border border-gray-300 rounded px-3 py-1.5 text-sm hover:bg-gray-50"
          >
            {shown ? 'Change' : 'Choose photo'}
          </button>
          {value && (
            <button type="button" onClick={remove} className="text-sm text-red-600 hover:underline">
              Remove
            </button>
          )}
        </div>
      </div>
      <input
        ref={inputRef}
        type="file"
        accept={ALLOWED_PHOTO_TYPES.join(',')}
        onChange={handleFile}
        className="hidden"
        aria-label="Profile photo"
      />
      <p className="text-xs text-gray-500 mt-1">JPG, PNG or WebP, up to 5 MB.</p>
      {error && <p className="text-red-600 text-sm mt-1">{error}</p>}
    </div>
  );
}
