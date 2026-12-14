import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';

import { getErrorMessage, settingsService } from '@/services';
import type { AppSettings } from '@/types';

/** Pengaturan dari config.yaml. Dipakai halaman Pengaturan dan halaman sesi. */
export function useSettings(enabled = true) {
  return useQuery({ queryKey: ['settings'], queryFn: settingsService.get, enabled });
}

export function useSaveSettings() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (config: AppSettings) => settingsService.save(config),
    onSuccess: (data) => {
      queryClient.setQueryData(['settings'], data);
      toast.success('Pengaturan disimpan');
    },
    onError: (error) => toast.error(getErrorMessage(error)),
  });
}
