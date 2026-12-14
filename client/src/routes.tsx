import { createBrowserRouter } from 'react-router-dom';

import { AppLayout, LivePage, NotFound } from '@/views';

export const router = createBrowserRouter([
  {
    element: <AppLayout />,
    children: [
      { path: '/', element: <LivePage /> },
      { path: '*', element: <NotFound /> },
    ],
  },
]);
