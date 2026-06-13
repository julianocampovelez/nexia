import { z } from 'zod/v4';

export const messageInputSchema = z.object({
  message: z
    .string()
    .min(1, 'El mensaje no puede estar vacío'),
});

export type MessageInput = z.infer<typeof messageInputSchema>;
