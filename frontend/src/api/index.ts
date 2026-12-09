import { httpApi } from './client'
import { mockApi } from './mocks'
import type { Api } from './types'

export const USE_MOCKS = import.meta.env.VITE_USE_MOCKS === 'true'
export const api: Api = USE_MOCKS ? mockApi : httpApi
export type * from './types'
