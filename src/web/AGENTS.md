# AGENTS - src/web

## Objetivo

Este módulo contiene la aplicación web de Nexia, responsable de la experiencia del cliente en los canales digitales. Integra la interfaz de usuario con los servicios del backend, el sistema de diseño definido en `DESIGN.md`, y las capacidades del agente inteligente.

Todo código generado debe cumplir con:

- **Mantenibilidad** — código legible y modificable por otros desarrolladores
- **Escalabilidad** — arquitectura preparada para crecimiento funcional
- **Coherencia visual** — fidelidad al sistema de diseño
- **Rendimiento** — optimización de assets, carga y renders
- **Accesibilidad** — navegación inclusiva sin depender de mouse

---

## Stack tecnológico

### Package Manager

**`pnpm` es el package manager obligatorio para este proyecto.**

Instrucciones de instalación:
- Instalar pnpm: `npm install -g pnpm`
- Verificar: `pnpm --version` (mínimo v8.0.0)
- Antes de empezar: `pnpm install` (instala todas las dependencias)

**Nunca usar `npm` o `yarn`.** Solo `pnpm`.

### Base
* **TypeScript** — tipado estricto en todo el proyecto
* **React 18+** — framework principal
* **Vite** — build tool y dev server
* **Tailwind CSS 4+** — framework de estilos basado en tokens

### Librerías principales
* **React Router v7** — navegación y ruteo
* **TanStack Query v5** — gestión de estado servidor y caché
* **React Hook Form v7** — gestión de formularios
* **Zod** — validación de esquemas y tipos
* **Axios** — cliente HTTP configurado
* **Zustand** — estado global (solo cuando sea imprescindible, no para datos remotos)

### Herramientas de desarrollo
* **Vitest** — testing unitario (ejecutar con `pnpm test`)
* **React Testing Library** — testing de componentes
* **ESLint** — linting (ejecutar con `pnpm lint`)
* **Prettier** — formateo (ejecutar con `pnpm format`)

---

## Sistema de diseño

La UI se construye **exclusivamente sobre los tokens y componentes definidos en `DESIGN.md`**. Antes de crear cualquier elemento, verificar:

1. ¿Existe un color en `colors`? Usar ese, no hex arbitrarios.
2. ¿Existe una tipografía en `typography`? Aplicar esa escala.
3. ¿Existe un componente en `components`? Crear instancia del mismo, no inventar variantes nuevas.
4. ¿Existe un spacing en `spacing`? Usarlo para paddings, gaps, margins.

**No introducir diseño ad-hoc.** Todo debe trazarse al DESIGN.md.

### Integración Tailwind ↔ Design Tokens

Los tokens del DESIGN.md deben estar disponibles como:

- **Variables CSS custom** en `src/web/styles/tokens.css` (autogeneradas desde DESIGN.md si es posible)
- **Configuración de Tailwind** en `tailwind.config.ts` para que `@apply` y clases de utilidad usen los tokens

Ejemplo:

```tsx
//  Correcto: usando token del DESIGN.md
<button className="px-8 py-4 rounded-full bg-ink text-on-primary font-button-md" />

// Incorrecto: colores / medidas arbitrarias
<button className="px-6 py-3 rounded-lg bg-[#222] text-white" />
```

---

## Arquitectura

### Principio fundamental: separación de responsabilidades

Cada archivo/carpeta debe tener **una única razón para cambiar**.

No mezclar:
- UI (componentes React)
- Lógica de negocio (hooks, servicios)
- Comunicación HTTP (clientes API)
- Transformación de datos (adapters)
- Validación (schemas Zod)

**Distribución esperada:**

| Capa | Responsabilidad | Ejemplos |
|---|---|---|
| **Pages** | Orquestación de features, composición de layouts | `ChatPage`, `ProductListPage`, `CheckoutPage` |
| **Components** | Renderizado visual, sin lógica de negocio | `Button`, `Card`, `ProductGrid` |
| **Hooks** | Lógica reutilizable, estados complejos | `useChat`, `useProductFilters`, `useCustomerSession` |
| **Services** | Llamadas HTTP y orquestación API | `chatService.ts`, `productService.ts` |
| **Adapters** | Transformación entre contratos API y tipos locales | `toProductDTO`, `toChatMessageVM` |
| **Schemas** | Validación de entradas y tipos Zod | `productFilterSchema`, `messageInputSchema` |

---

### Arquitectura basada en features

Organizar **por dominio funcional**, no por tipo técnico.

 **Correcto:**
```text
src/web/
├── features/
│   ├── chat/              # dominio: conversación asistida
│   │   ├── api/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── types.ts
│   │   ├── schemas.ts
│   │   └── index.ts       # exports públicos
│   │
│   ├── authentication/     # dominio: autenticación
│   ├── products/           # dominio: catálogo
│   └── orders/             # dominio: compra / histórico
│
├── shared/                # componentes y utilidades transversales
├── app/                   # configuración global
└── main.tsx
```

**Evitar:**
```text
src/web/
├── components/
├── pages/
├── hooks/
├── services/
```

Cada feature es **autónoma** — si se elimina la carpeta, no debe dejar orphans.

---

## Convenciones de código

### Importaciones — Path aliases obligatorios

**Alias configurado:**
```
@/* → src/web/*
```

 **Correcto:**
```ts
import { Button } from "@/shared/components/Button";
import { useChat } from "@/features/chat/hooks";
import { chatService } from "@/features/chat/api";
```

**Incorrecto:**
```ts
import { Button } from "../../../../shared/components/Button";
import useChat from "../../../features/chat/hooks/useChat";
```

### Nombres de archivo

| Tipo | Convención | Ejemplos |
|---|---|---|
| **Componentes React** | `PascalCase.tsx` | `ChatMessage.tsx`, `ProductCard.tsx` |
| **Hooks** | `useXxx.ts` | `useChat.ts`, `useProductFilter.ts` |
| **Servicios** | `camelCase.ts` | `chatService.ts`, `productService.ts` |
| **Adapters** | `camelCase.ts` | `toProductDTO.ts`, `toChatMessageVM.ts` |
| **Schemas** | `camelCase.ts` | `productFilterSchema.ts`, `messageInputSchema.ts` |
| **Tipos** | `PascalCase.ts` o `index.ts` | `ChatMessage.ts` o `types.ts` en el feature |
| **Utils** | `camelCase.ts` | `formatPrice.ts`, `parseDate.ts` |

### Componentes

Principios obligatorios:

- **Pequeño** — máx. ~200 líneas. Si crece más, dividir.
- **Reutilizable** — no debe contener datos específicos de un caso.
- **Desacoplado** — no debe conocer contexto de negocio.
- **Testeables** — debe poder mockearse props, no debe tener side-effects globales.

**Estructura de un componente:**

```tsx
import { FC, ReactNode } from 'react';
import { cn } from "@/shared/lib/cn";

interface ChatMessageProps {
  message: string;
  sender: 'agent' | 'user';
  timestamp: Date;
}

export const ChatMessage: FC<ChatMessageProps> = ({ message, sender, timestamp }) => {
  return (
    <div
      className={cn(
        'rounded-lg px-4 py-3 text-body-md',
        sender === 'agent'
          ? 'bg-soft-cloud text-ink'
          : 'bg-ink text-on-primary'
      )}
    >
      <p>{message}</p>
      <span className="text-xs text-mute">{timestamp.toLocaleTimeString()}</span>
    </div>
  );
};
```

### Hooks

Extraer **toda lógica reutilizable** a hooks.

**Criterio:** Si la lógica se repite en 2+ componentes, es hook.

```ts
//  Correcto: lógica extraída
export const useChat = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const { mutate: sendMessage } = useMutation(() => chatService.send(...));
  
  return { messages, sendMessage };
};

// En componente:
const { messages, sendMessage } = useChat();
```

### Estado

**Priorización (en orden):**

1. **useState** — estado local del componente
2. **useReducer** — estado complejo con múltiples acciones
3. **Context API** — estado compartido entre ramas del árbol (no abuso)
4. **TanStack Query** — datos remotos (GET, caché, sincronización)
5. **Zustand** — estado global **REAL SOLAMENTE** (autenticación activa, tema global)

**Nunca:**
- Convertir Zustand en "base de datos de aplicación"
- Guardar datos de API en Zustand (TanStack Query es para eso)
- Crear 5+ stores Zustand por cada página

### Llamadas HTTP

**Regla de oro:** Nunca hacer llamadas directamente en componentes.

```ts
// Prohibido
const MyComponent = () => {
  useEffect(() => {
    axios.get('/api/products').then(setData);
  }, []);
};

//  Obligatorio
const useProducts = () => {
  const { data, isLoading } = useQuery({
    queryKey: ['products'],
    queryFn: () => productService.fetchAll()
  });
  return { data, isLoading };
};

const MyComponent = () => {
  const { data, isLoading } = useProducts();
};
```

**Capas de servicio (`features/*/api/`):**

```ts
// src/features/products/api/productService.ts
import { apiClient } from "@/shared/api";
import { ProductDTO } from "../types";

export const productService = {
  fetchAll: async (): Promise<ProductDTO[]> => {
    const response = await apiClient.get('/products');
    return response.data;
  },

  fetchById: async (id: string): Promise<ProductDTO> => {
    const response = await apiClient.get(`/products/${id}`);
    return response.data;
  },
};
```

### Tipado

**No usar `any` salvo justificación excepcional.**

Siempre definir:

```ts
//  Tipos claros
interface ChatMessage {
  id: string;
  content: string;
  sender: 'user' | 'agent';
  timestamp: Date;
}

interface ProductFilter {
  category?: string;
  priceRange?: [number, number];
  inStock?: boolean;
}

//  DTOs para APIs
type ProductDTO = {
  id: string;
  name: string;
  price: number;
};

// Evitar
const data: any = {};
```

### Validación

Usar **Zod + React Hook Form** en cada formulario.

```ts
// src/features/chat/schemas.ts
import { z } from 'zod';

export const messageInputSchema = z.object({
  message: z.string().min(1, 'El mensaje no puede estar vacío').max(500),
});

export type MessageInput = z.infer<typeof messageInputSchema>;
```

En componente:

```tsx
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { messageInputSchema, type MessageInput } from '../schemas';

export const ChatInput = () => {
  const { register, handleSubmit, formState: { errors } } = useForm<MessageInput>({
    resolver: zodResolver(messageInputSchema),
  });

  const onSubmit = (data: MessageInput) => {
    console.log(data.message);
  };

  return (
    <form onSubmit={handleSubmit(onSubmit)}>
      <input {...register('message')} className="px-4 py-2 border border-hairline rounded-md" />
      {errors.message && <span className="text-sale">{errors.message.message}</span>}
    </form>
  );
};
```

### Manejo de errores

Todos los errores deben:

1. **Ser capturados** — try-catch o error boundary
2. **Mostrarse al usuario** — toast, modal, o inline message
3. **Registrarse** — enviar a logging service
4. **Fallback amigable** — no exponer stack trace interno

```tsx
import { toast } from "@/shared/ui/toast"; // o toast library

export const useProducts = () => {
  return useQuery({
    queryKey: ['products'],
    queryFn: async () => {
      try {
        const data = await productService.fetchAll();
        return data;
      } catch (error) {
        toast.error('No pudimos cargar los productos. Intenta de nuevo.');
        logError(error, { context: 'useProducts' });
        throw error;
      }
    },
  });
};
```

### Estilos con Tailwind CSS

**Regla:** Todo viene del `DESIGN.md`. Tailwind es el vehículo.

**Clases largas y ad-hoc:**
```tsx
<div className="flex items-center justify-between rounded-lg border border-gray-200 bg-white px-4 py-2 shadow-sm hover:bg-gray-50">
  Click me
</div>
```

 **Extraído a componente + tokens:**
```tsx
<Button variant="primary">Click me</Button>

// src/shared/components/Button.tsx
export const Button: FC<ButtonProps> = ({ variant, children }) => {
  const styles = {
    primary: 'bg-ink text-on-primary rounded-full px-8 py-4 font-button-md',
    secondary: 'bg-soft-cloud text-ink rounded-full px-8 py-4 font-button-md',
  };
  
  return <button className={styles[variant]}>{children}</button>;
};
```

**Principios:**

- Componentes de UI reutilizables para patrones que se repiten
- Extraer clases comunes a `@apply` si hay muchas instancias
- **Nunca** introducir `text-[#abc123]` o `bg-[#xyz]` — debe venir del token
- Usa `cn()` utility para merge condicional de clases

---

## Estructura de carpetas recomendada

```text
src/web/
│
├── app/                        # configuración global
│   ├── router/
│   │   └── routes.tsx         # todas las rutas en un lugar
│   ├── providers/
│   │   ├── QueryProvider.tsx
│   │   ├── ThemeProvider.tsx
│   │   └── index.tsx          # composición de providers
│   ├── layouts/
│   │   ├── MainLayout.tsx
│   │   └── AuthLayout.tsx
│   └── config/
│       ├── env.ts
│       └── constants.ts
│
├── features/                   # dominios funcionales
│   │
│   ├── chat/
│   │   ├── api/
│   │   │   ├── chatService.ts
│   │   │   └── hooks.ts       # si hay, useQuery para chat
│   │   ├── components/
│   │   │   ├── ChatMessage.tsx
│   │   │   ├── ChatInput.tsx
│   │   │   └── ChatWindow.tsx
│   │   ├── hooks/
│   │   │   ├── useChat.ts
│   │   │   └── useChatMessages.ts
│   │   ├── pages/
│   │   │   └── ChatPage.tsx
│   │   ├── types.ts
│   │   ├── schemas.ts
│   │   └── index.ts           # exports públicos
│   │
│   ├── authentication/
│   │   ├── api/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── types.ts
│   │   ├── schemas.ts
│   │   └── index.ts
│   │
│   ├── products/
│   │   ├── api/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── pages/
│   │   ├── adapters/          # transformación API → tipos locales
│   │   ├── types.ts
│   │   ├── schemas.ts
│   │   └── index.ts
│   │
│   └── orders/
│       └── ...
│
├── shared/                     # código compartido entre features
│   ├── api/
│   │   ├── apiClient.ts       # instancia axios configurada
│   │   └── hooks.ts           # useQuery, useMutation comunes
│   ├── components/
│   │   ├── Button.tsx
│   │   ├── Card.tsx
│   │   ├── Input.tsx
│   │   ├── Modal.tsx
│   │   ├── Toast.tsx
│   │   └── index.ts
│   ├── hooks/
│   │   ├── useDebounce.ts
│   │   ├── useLocalStorage.ts
│   │   └── index.ts
│   ├── lib/
│   │   ├── cn.ts              # utility para merge de clases
│   │   ├── formatPrice.ts
│   │   ├── parseDate.ts
│   │   └── index.ts
│   ├── constants/
│   │   ├── apiConstants.ts
│   │   └── uiConstants.ts
│   ├── types/
│   │   ├── api.ts             # tipos globales de API
│   │   └── ui.ts
│   └── utils/
│       └── errorHandler.ts
│
├── styles/
│   ├── tokens.css             # variables CSS del DESIGN.md
│   ├── globals.css
│   └── tailwind.css
│
├── assets/
│   ├── icons/
│   └── images/
│
├── App.tsx
├── main.tsx
└── vite-env.d.ts
```

---

## Testing

### Setup y ejecución

**Instalar dependencias de test:**
```bash
pnpm install
```

**Ejecutar tests:**
```bash
pnpm test              # modo watch
pnpm test:ui           # interfaz visual
pnpm test:coverage     # reporte de cobertura
```

### Cobertura esperada
- **Componentes aislados:** mínimo 70%
- **Hooks:** mínimo 80%
- **Servicios:** mínimo 90%

### Herramientas
- **Vitest** — test runner, ejecutado con `pnpm test`
- **React Testing Library** — renderizar y testear componentes
- **MSW** (Mock Service Worker) — mockar llamadas HTTP

### Ejemplo de test

```ts
import { render, screen } from '@testing-library/react';
import { ChatMessage } from './ChatMessage';

describe('ChatMessage', () => {
  it('renderiza el mensaje del usuario', () => {
    render(
      <ChatMessage
        message="Hola agente"
        sender="user"
        timestamp={new Date()}
      />
    );

    expect(screen.getByText('Hola agente')).toBeInTheDocument();
  });

  it('aplica estilos diferentes para agente', () => {
    const { container } = render(
      <ChatMessage
        message="Hola usuario"
        sender="agent"
        timestamp={new Date()}
      />
    );

    const div = container.querySelector('div');
    expect(div).toHaveClass('bg-soft-cloud');
  });
});
```

---

## Accesibilidad (A11y)

Todos los componentes deben cumplir **mínimo WCAG 2.1 AA**.

-  Navegación por teclado (Tab, Enter, Esc)
-  Labels accesibles (`<label htmlFor>`, aria-label)
-  ARIA attributes cuando sea necesario (`aria-hidden`, `aria-live`, `role`)
-  Contraste mínimo 4.5:1 para texto
-  No depender únicamente de color para comunicar información

```tsx
//  Correcto
<label htmlFor="chat-input">Tu mensaje:</label>
<input
  id="chat-input"
  aria-describedby="input-help"
  role="textbox"
/>
<span id="input-help" className="text-xs text-mute">
  Máximo 500 caracteres
</span>

// Incorrecto
<input placeholder="Tu mensaje..." />
```

---

## Rendimiento

### Setup inicial y desarrollo

**Primeros pasos:**
```bash
pnpm install           # instalar todas las dependencias
pnpm dev               # iniciar servidor de desarrollo (Vite)
pnpm build             # compilar para producción
pnpm preview           # previsualizar build en local
```

### Optimizaciones obligatorias

1. **Code splitting** — rutas lazy-loaded con `React.lazy()`
2. **Image optimization** — WebP, srcset, lazy-loading
3. **Bundle analysis** — verificar bundle size con `pnpm run analyze` (con `vite-plugin-visualizer`)
4. **Caché agresiva** — TanStack Query, HTTP caching headers
5. **Memoización selectiva** — `useMemo`, `useCallback` solo donde realmente impacta

### Example: Rutas lazy-loaded

```tsx
// src/app/router/routes.tsx
import { lazy } from 'react';

const ChatPage = lazy(() => import('@/features/chat/pages/ChatPage'));
const ProductListPage = lazy(() => import('@/features/products/pages/ProductListPage'));

export const routes = [
  { path: '/chat', element: <ChatPage /> },
  { path: '/products', element: <ProductListPage /> },
];
```

---

## Relación con otros módulos

### `src/api`
- Consumir **únicamente contratos públicos** publicados por backend
- No duplicar validaciones o reglas de negocio
- Mantener servicios aislados por feature (`chatService.ts`, `productService.ts`)

### `src/agents`
- Representar visualmente las **capacidades conversacionales** del agente
- Respetar los tipos y contratos que expone el agente
- No implementar lógica del agente en el frontend

### `src/core`
- Consumir componentes base cuando existan
- No reinventar utilidades si existen en core

---

## Checklist para code review

Antes de mergear, verificar:

- [ ] Código sigue arquitectura de features
- [ ] No hay rutas relativas largas (todo va por `@/`)
- [ ] Todos los tokens visuales vienen del DESIGN.md
- [ ] No hay `any` tipos sin justificación
- [ ] Componentes tienen tipos claros (Props interface)
- [ ] HTTP calls en servicios, no en componentes
- [ ] Formularios validados con Zod + React Hook Form
- [ ] Tests agregan cobertura real (no mockan todo)
- [ ] Accesibilidad considerada (labels, ARIA, teclado)
- [ ] No hay console.log ni comentarios de debug
- [ ] Import statements usan path aliases

---

## Resultado esperado

El frontend debe ser:

 **Modular** — features autónomas, reutilizables
 **Escalable** — preparado para 10x funcionalidad
 **Tipado** — máxima seguridad TypeScript
 **Consistente** — 100% fidelidad al DESIGN.md
 **Performante** — <3s load, optimizaciones aplicadas
 **Accesible** — sin barreras para navegación
 **Testeable** — capas bien separadas
 **Mantenible** — código claro, convenciones uniformes
