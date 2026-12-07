import { useEffect, useState } from 'react';
import { adminGet } from '../lib/adminApi';

interface Result<T> {
  key: string;
  data?: T;
  error?: Error;
}

/**
 * GET an admin endpoint. `nonce` forces a refetch. `data` keeps the previous value while a
 * refetch is in flight; `loading` is derived (no synchronous setState inside the effect).
 */
export function useAdminQuery<T>(path: string, nonce: number) {
  const reqKey = `${path}|${nonce}`;
  const [res, setRes] = useState<Result<T> | null>(null);

  useEffect(() => {
    let cancelled = false;
    adminGet<T>(path)
      .then((data) => {
        if (!cancelled) setRes({ key: reqKey, data });
      })
      .catch((e: unknown) => {
        if (!cancelled) setRes({ key: reqKey, error: e instanceof Error ? e : new Error('Request failed') });
      });
    return () => {
      cancelled = true;
    };
  }, [path, reqKey]);

  const loading = res?.key !== reqKey;
  return { data: res?.data, error: loading ? undefined : res?.error, loading };
}
