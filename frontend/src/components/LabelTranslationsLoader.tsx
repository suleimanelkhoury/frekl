/**
 * LabelTranslationsLoader — fetches the user's row-label translations
 * once and feeds the display cache (utils/labelDisplay). Mounted once
 * inside the app shell; renders nothing.
 */

import { useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { labelTranslationsApi } from '../api';
import { useAuth } from '../hooks/useAuth';
import { queryKeys } from '../utils/queryKeys';
import { setLabelTranslations } from '../utils/labelDisplay';

export function LabelTranslationsLoader() {
  const { user } = useAuth();
  const { data } = useQuery({
    queryKey: queryKeys.labelTranslations.list,
    queryFn: labelTranslationsApi.list,
    enabled: !!user,
    staleTime: Infinity,
  });

  useEffect(() => {
    if (data) setLabelTranslations(data);
  }, [data]);

  return null;
}
