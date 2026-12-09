import { toast } from 'sonner'
import { ApiError } from '@/api/client'

/** HTTP errors are already toasted by the client; toast the rest. */
export const toastError = (error: Error) => {
  if (!(error instanceof ApiError)) toast.error(error.message)
}
