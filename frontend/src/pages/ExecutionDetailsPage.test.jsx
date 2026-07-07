import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { vi } from 'vitest';

import ExecutionDetailsPage from './ExecutionDetailsPage';

vi.mock('../hooks/useExecutions', () => ({
  useExecution: () => ({
    data: {
      id: 'execution-1',
      pipeline_id: 'pipeline-1',
      pipeline_name: 'Sample Pipeline',
      status: 'RUNNING',
      started_at: '2024-01-01T00:00:00Z',
      completed_at: null,
      total_duration: 12,
      tasks: [
        {
          id: 'task-1',
          task_id: 'task-1',
          task_name: 'Build',
          status: 'RUNNING',
          started_at: '2024-01-01T00:00:00Z',
          completed_at: null,
          duration: 5,
          error_message: '',
        },
      ],
    },
    loading: false,
    error: null,
  }),
}));

vi.mock('../hooks/useExecutionSocket', () => ({
  useExecutionSocket: () => ({ connectionState: 'connected', error: null }),
}));

describe('ExecutionDetailsPage', () => {
  it('renders execution details and task information', () => {
    render(
      <MemoryRouter initialEntries={['/executions/execution-1']}>
        <Routes>
          <Route path="/executions/:executionId" element={<ExecutionDetailsPage />} />
        </Routes>
      </MemoryRouter>,
    );

    expect(screen.getByText('Execution Details')).toBeInTheDocument();
    expect(screen.getByText('Sample Pipeline')).toBeInTheDocument();
    expect(screen.getByText('Build')).toBeInTheDocument();
    expect(screen.getByText('RUNNING')).toBeInTheDocument();
  });
});
