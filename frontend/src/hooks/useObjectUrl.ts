import { useEffect, useState } from 'react';

/**
 * Preview URL for a File. The URL is created and revoked inside the effect so
 * it stays valid across React StrictMode's mount/cleanup/mount cycle in dev
 * (a URL made during render would be revoked by that first cleanup).
 */
export function useObjectUrl(file: File | null): string | null {
  const [url, setUrl] = useState<string | null>(null);

  useEffect(() => {
    if (!file) {
      setUrl(null);
      return;
    }
    const objectUrl = URL.createObjectURL(file);
    setUrl(objectUrl);
    return () => URL.revokeObjectURL(objectUrl);
  }, [file]);

  return url;
}
