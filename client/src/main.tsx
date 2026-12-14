import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { RouterProvider } from 'react-router-dom';

import { LiveSessionProvider } from '@/contexts';
import { router } from '@/routes';

import './index.css';

const queryClient = new QueryClient({
  defaultOptions: { queries: { retry: 1, staleTime: 30_000 } },
});

createRoot(document.getElementById('root') as HTMLElement).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <LiveSessionProvider>
        <RouterProvider router={router} />
      </LiveSessionProvider>
    </QueryClientProvider>
  </StrictMode>
);
