import { useMutation } from '@tanstack/react-query';
import { toast } from 'sonner';

import { getErrorMessage, sessionService } from '@/services';

/** Tombol Start/Stop. Hasilnya (status, transkrip, ringkasan) datang lewat WebSocket. */
export function useSessionControls() {
  const start = useMutation({
    mutationFn: () => sessionService.start(),
    onError: (error) => toast.error(getErrorMessage(error)),
  });
  const stop = useMutation({
    mutationFn: () => sessionService.stop(),
    onError: (error) => toast.error(getErrorMessage(error)),
  });
  return { start, stop, isPending: start.isPending || stop.isPending };
}
