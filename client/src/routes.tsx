import { createBrowserRouter } from 'react-router-dom';

import { AppLayout, LivePage, NotFound, SettingsPage } from '@/views';

export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      { path: '/', element: <LivePage /> },
      { path: '/pengaturan', element: <SettingsPage /> },
      { path: '*', element: <NotFound /> },
    ],
  },
]);
