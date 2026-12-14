import { useQuery } from '@tanstack/react-query';

import { deviceService } from '@/services';

/** Daftar mikrofon & perangkat loopback. Diambil ulang saat jendela kembali difokuskan,
 *  supaya headset yang baru dicolok ikut muncul. */
export function useDevices(enabled: boolean) {
  return useQuery({ queryKey: ['devices'], queryFn: deviceService.list, enabled });
}
