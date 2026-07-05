import { useEffect, useState } from "react";
import { getPlatformInfo } from "../services/api";
import type { PlatformInfo } from "../types";

export function usePlatformInfo() {
  const [info, setInfo] = useState<PlatformInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    getPlatformInfo()
      .then(setInfo)
      .catch((err: Error) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  return { info, loading, error };
}
