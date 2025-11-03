# Frontend Client (React + TypeScript)

Modern React-based frontend for the workflow automation application. Provides an intuitive visual workflow builder with drag-and-drop interface powered by React Flow.

## Technology Stack

- **Framework**: React 18
- **Language**: TypeScript 4.5+
- **Build Tool**: Vite 4.0
- **State Management**:
  - TanStack Query (React Query) - Server state
  - Zustand - Client state
- **UI Components**:
  - shadcn/ui - Component library
  - Radix UI - Accessible primitives
  - Tailwind CSS - Styling
- **Workflow Editor**: React Flow
- **File Upload**: React Dropzone
- **Forms**: React Hook Form + Zod validation
- **HTTP Client**: Axios

## Directory Structure

```
client/
├── src/
│   ├── main.tsx              # Application entry point
│   ├── App.tsx               # Root component
│   ├── types.ts              # TypeScript type definitions
│   ├── api.ts                # API client layer
│   │
│   ├── routes/               # Page components
│   │   ├── index.tsx         # Route configuration
│   │   ├── WorkflowListPage.tsx
│   │   ├── WorkflowEditorPage.tsx
│   │   └── ExecutionHistoryPage.tsx
│   │
│   ├── components/           # Reusable components
│   │   ├── ui/               # shadcn/ui base components
│   │   │   ├── button.tsx
│   │   │   ├── card.tsx
│   │   │   ├── dialog.tsx
│   │   │   ├── input.tsx
│   │   │   └── ...
│   │   │
│   │   ├── workflow/         # Workflow-specific components
│   │   │   ├── WorkflowCanvas.tsx     # React Flow canvas
│   │   │   ├── NodeCard.tsx           # Node display card
│   │   │   └── NodeConfigPanel.tsx    # Node configuration
│   │   │
│   │   ├── nodes/            # Node configuration UIs
│   │   │   ├── ExtractTextConfig.tsx
│   │   │   ├── GenerativeAIConfig.tsx
│   │   │   └── FormatterConfig.tsx
│   │   │
│   │   ├── FileUploader.tsx  # File upload component
│   │   └── ExecutionStatus.tsx # Execution status display
│   │
│   ├── hooks/                # Custom React hooks
│   │   ├── useWorkflows.ts   # Workflow CRUD operations
│   │   ├── useNodes.ts       # Node management
│   │   ├── useExecutions.ts  # Execution management
│   │   └── useFileUpload.ts  # File upload logic
│   │
│   └── styles/
│       └── globals.css       # Global styles
│
├── public/                   # Static assets
├── package.json              # Dependencies
├── tsconfig.json             # TypeScript configuration
├── vite.config.ts            # Vite configuration
├── tailwind.config.js        # Tailwind CSS configuration
├── postcss.config.js         # PostCSS configuration
└── README.md                 # This file
```

## Prerequisites

- Node.js 16+ and npm/yarn/pnpm
- Backend API running on port 8000

## Setup

### 1. Install Dependencies

```bash
npm install
# or
yarn install
# or
pnpm install
```

### 2. Environment Variables

Create `.env` file in the `client/` directory:

```env
VITE_API_BASE_URL=http://localhost:8000
```

### 3. Start Development Server

```bash
npm run dev
# or
yarn dev
# or
pnpm dev
```

Access the application at: http://localhost:3000

## Available Scripts

```bash
# Development server with hot reload
npm run dev

# Build for production
npm run build

# Preview production build
npm run preview

# Type checking
npm run type-check

# Linting
npm run lint

# Format code
npm run format
```

## Key Features

### 1. Workflow List Page

- Display all workflows in a grid/list view
- Create new workflows
- Navigate to workflow editor
- View workflow details

### 2. Workflow Editor Page

Visual workflow builder with:
- **Canvas**: React Flow canvas for node arrangement
- **Node Palette**: Add nodes (Extract Text, Generative AI, Formatter)
- **Node Configuration**: Configure each node's settings
- **File Upload**: Upload PDF files for processing
- **Execution**: Run workflows and view results

### 3. Execution History Page

- View all workflow executions
- Filter by status (pending, running, completed, failed)
- View execution details and output data
- Retry failed executions

## Component Architecture

### API Communication Layer

```typescript
// src/api.ts
import axios from 'axios';

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const workflowApi = {
  getAll: () => apiClient.get('/workflows'),
  getById: (id: string) => apiClient.get(`/workflows/${id}`),
  create: (data: CreateWorkflowDto) => apiClient.post('/workflows', data),
  addNode: (id: string, node: NodeDto) =>
    apiClient.post(`/workflows/${id}/nodes`, node),
  run: (id: string) => apiClient.post(`/workflows/${id}/run`),
};
```

### Custom Hooks Pattern

```typescript
// src/hooks/useWorkflows.ts
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { workflowApi } from '../api';

export function useWorkflows() {
  const queryClient = useQueryClient();

  const { data: workflows, isLoading } = useQuery({
    queryKey: ['workflows'],
    queryFn: workflowApi.getAll,
  });

  const createMutation = useMutation({
    mutationFn: workflowApi.create,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['workflows'] });
    },
  });

  return {
    workflows: workflows?.data ?? [],
    isLoading,
    createWorkflow: createMutation.mutate,
  };
}
```

### Component Structure

```tsx
// src/routes/WorkflowListPage.tsx
import { useWorkflows } from '../hooks/useWorkflows';
import { Button } from '../components/ui/button';
import { Card } from '../components/ui/card';

export function WorkflowListPage() {
  const { workflows, isLoading, createWorkflow } = useWorkflows();

  if (isLoading) return <div>Loading...</div>;

  return (
    <div className="container mx-auto p-4">
      <h1 className="text-3xl font-bold mb-6">Workflows</h1>

      <Button onClick={() => createWorkflow({ name: 'New Workflow' })}>
        Create Workflow
      </Button>

      <div className="grid grid-cols-3 gap-4 mt-6">
        {workflows.map((workflow) => (
          <Card key={workflow.id}>
            <h3>{workflow.name}</h3>
            <p>{workflow.nodes.length} nodes</p>
          </Card>
        ))}
      </div>
    </div>
  );
}
```

## React Flow Integration

### Workflow Canvas Component

```tsx
// src/components/workflow/WorkflowCanvas.tsx
import ReactFlow, {
  Background,
  Controls,
  MiniMap,
  Node,
  Edge,
} from 'reactflow';
import 'reactflow/dist/style.css';

interface WorkflowCanvasProps {
  nodes: Node[];
  edges: Edge[];
  onNodesChange: (changes: any) => void;
  onEdgesChange: (changes: any) => void;
}

export function WorkflowCanvas({
  nodes,
  edges,
  onNodesChange,
  onEdgesChange,
}: WorkflowCanvasProps) {
  return (
    <div className="h-screen w-full">
      <ReactFlow
        nodes={nodes}
        edges={edges}
        onNodesChange={onNodesChange}
        onEdgesChange={onEdgesChange}
        fitView
      >
        <Background />
        <Controls />
        <MiniMap />
      </ReactFlow>
    </div>
  );
}
```

## Node Configuration Components

### Generative AI Config

```tsx
// src/components/nodes/GenerativeAIConfig.tsx
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';

const schema = z.object({
  provider: z.enum(['gemini', 'openai', 'anthropic']),
  model: z.string().min(1),
  prompt: z.string().min(1),
  temperature: z.number().min(0).max(2),
  max_tokens: z.number().min(1).max(4000),
});

type FormData = z.infer<typeof schema>;

export function GenerativeAIConfig({ onSubmit }: Props) {
  const { register, handleSubmit, formState: { errors } } = useForm<FormData>({
    resolver: zodResolver(schema),
    defaultValues: {
      provider: 'gemini',
      model: 'gemini-2.0-flash',
      temperature: 0.7,
      max_tokens: 1000,
    },
  });

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <select {...register('provider')}>
        <option value="gemini">Google Gemini</option>
        <option value="openai">OpenAI GPT</option>
        <option value="anthropic">Anthropic Claude</option>
      </select>

      <input {...register('model')} placeholder="Model name" />
      <textarea {...register('prompt')} placeholder="Enter prompt..." />

      <input
        type="number"
        step="0.1"
        {...register('temperature', { valueAsNumber: true })}
      />

      <input
        type="number"
        {...register('max_tokens', { valueAsNumber: true })}
      />

      <button type="submit">Save Configuration</button>
    </form>
  );
}
```

## File Upload Component

```tsx
// src/components/FileUploader.tsx
import { useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { useFileUpload } from '../hooks/useFileUpload';

interface FileUploaderProps {
  workflowId: string;
  onUploadComplete: (fileId: string) => void;
}

export function FileUploader({ workflowId, onUploadComplete }: FileUploaderProps) {
  const { uploadFile, isUploading } = useFileUpload(workflowId);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      uploadFile(acceptedFiles[0], {
        onSuccess: (data) => onUploadComplete(data.file_id),
      });
    }
  }, [uploadFile, onUploadComplete]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { 'application/pdf': ['.pdf'] },
    maxFiles: 1,
  });

  return (
    <div
      {...getRootProps()}
      className={`
        border-2 border-dashed rounded-lg p-8 text-center cursor-pointer
        ${isDragActive ? 'border-blue-500 bg-blue-50' : 'border-gray-300'}
      `}
    >
      <input {...getInputProps()} />
      {isUploading ? (
        <p>Uploading...</p>
      ) : isDragActive ? (
        <p>Drop the PDF file here...</p>
      ) : (
        <p>Drag & drop a PDF file, or click to select</p>
      )}
    </div>
  );
}
```

## TypeScript Types

```typescript
// src/types.ts

export enum NodeType {
  EXTRACT_TEXT = 'extract_text',
  GENERATIVE_AI = 'generative_ai',
  FORMATTER = 'formatter',
}

export enum ExecutionStatus {
  PENDING = 'pending',
  RUNNING = 'running',
  COMPLETED = 'completed',
  FAILED = 'failed',
}

export interface Workflow {
  id: string;
  name: string;
  nodes: WorkflowNode[];
  created_at: string;
  updated_at: string;
}

export interface WorkflowNode {
  id: string;
  node_type: NodeType;
  config: Record<string, any>;
  order: number;
}

export interface WorkflowExecution {
  id: string;
  workflow_id: string;
  status: ExecutionStatus;
  input_data?: Record<string, any>;
  output_data?: Record<string, any>;
  error_message?: string;
  started_at?: string;
  completed_at?: string;
  created_at: string;
}

export interface UploadedFile {
  id: string;
  workflow_id: string;
  filename: string;
  file_path: string;
  content_type: string;
  file_size: number;
  uploaded_at: string;
}
```

## Styling with Tailwind CSS

### Configuration

```javascript
// tailwind.config.js
module.exports = {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        primary: {
          50: '#f0f9ff',
          500: '#3b82f6',
          600: '#2563eb',
        },
      },
    },
  },
  plugins: [],
};
```

### Usage

```tsx
<div className="container mx-auto p-4">
  <h1 className="text-3xl font-bold text-gray-900 mb-6">
    Workflow Editor
  </h1>

  <button className="px-4 py-2 bg-primary-500 text-white rounded-lg hover:bg-primary-600 transition-colors">
    Run Workflow
  </button>
</div>
```

## State Management

### TanStack Query (Server State)

```typescript
// Caching, refetching, and synchronization
const { data, isLoading, error } = useQuery({
  queryKey: ['workflow', id],
  queryFn: () => workflowApi.getById(id),
  staleTime: 5000, // 5 seconds
});
```

### Zustand (Client State)

```typescript
// src/stores/editorStore.ts
import { create } from 'zustand';

interface EditorState {
  selectedNodeId: string | null;
  setSelectedNodeId: (id: string | null) => void;
}

export const useEditorStore = create<EditorState>((set) => ({
  selectedNodeId: null,
  setSelectedNodeId: (id) => set({ selectedNodeId: id }),
}));
```

## Testing

### Unit Tests (Vitest)

```typescript
// src/components/__tests__/FileUploader.test.tsx
import { render, screen } from '@testing-library/react';
import { FileUploader } from '../FileUploader';

describe('FileUploader', () => {
  it('renders upload area', () => {
    render(<FileUploader workflowId="123" onUploadComplete={() => {}} />);
    expect(screen.getByText(/drag & drop/i)).toBeInTheDocument();
  });
});
```

### Run Tests

```bash
npm run test
npm run test:ui  # Interactive UI
npm run test:coverage
```

## Build and Deployment

### Production Build

```bash
npm run build
```

Output directory: `dist/`

### Preview Production Build

```bash
npm run preview
```

### Environment-Specific Builds

```bash
# Development
npm run build -- --mode development

# Staging
npm run build -- --mode staging

# Production
npm run build -- --mode production
```

## Performance Optimization

### Code Splitting

```typescript
// Lazy load routes
import { lazy, Suspense } from 'react';

const WorkflowEditorPage = lazy(() => import('./routes/WorkflowEditorPage'));

function App() {
  return (
    <Suspense fallback={<div>Loading...</div>}>
      <WorkflowEditorPage />
    </Suspense>
  );
}
```

### Memoization

```typescript
import { memo, useMemo, useCallback } from 'react';

const NodeCard = memo(({ node }: Props) => {
  // Component only re-renders if node changes
  return <div>{node.name}</div>;
});

function WorkflowEditor() {
  const expensiveValue = useMemo(() => computeValue(), [dependency]);
  const handleClick = useCallback(() => doSomething(), [dependency]);
}
```

## Common Issues

### TypeScript Errors

Ensure `@types` packages are installed:
```bash
npm install --save-dev @types/react @types/react-dom
```

### Vite Port Already in Use

Change port in `vite.config.ts`:
```typescript
export default defineConfig({
  server: {
    port: 3001,
  },
});
```

### API Connection Issues

- Verify backend is running on port 8000
- Check `VITE_API_BASE_URL` in `.env`
- Enable CORS in FastAPI backend

### React Flow Not Rendering

Ensure parent container has explicit height:
```css
.workflow-canvas-container {
  height: 100vh;
  width: 100%;
}
```

## Resources

- [React Documentation](https://react.dev/)
- [TypeScript Documentation](https://www.typescriptlang.org/docs/)
- [Vite Documentation](https://vitejs.dev/)
- [TanStack Query](https://tanstack.com/query/latest)
- [React Flow](https://reactflow.dev/)
- [shadcn/ui](https://ui.shadcn.com/)
- [Tailwind CSS](https://tailwindcss.com/)
- [React Hook Form](https://react-hook-form.com/)
- [Zod](https://zod.dev/)
