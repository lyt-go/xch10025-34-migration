import { request } from './client'

export type Delivery = {
  id: string
  output_id: number
  deliverable_no: string
  kind: string
  duplicate_of: string | null
  project_key: string | null
  status: string
  receiver: string
  qualification: string
  receipt: string
  source: string
  registered_by: string
  sender: string
  created_at: string
}

export type LegacyConclusion = {
  id: number
  project_key: string
  output_id: number
  project_name: string
  output_title: string
  applicant: string
  original_text: string
  status: string
  delivery_status: string
}

export type ProjectRef = {
  id: string
  project_key: string
  output_id: number
  relation: string
  basis_kind: string
  basis_no: string
  verified: boolean
  source: string
  reason: string
}

export type DeliveryProject = {
  key: string
  project_id: number
  name: string
  role: string
  leader: string
  concluder: string
  qualification: string
  verified_reference: boolean
  available: string
  delivery: Delivery | null
}

export type DeliverySnapshot = {
  mode: string
  mode_label: string
  generation: number
  projects: DeliveryProject[]
  outputs: {
    output_id: number
    title: string
    authors: string
    registrar: string
    owner_project_name: string
    same_leader_only: boolean
    references: ProjectRef[]
  }[]
  references: ProjectRef[]
  deliveries: Delivery[]
  legacy_conclusions: LegacyConclusion[]
  legacy_project_entries: {
    id: string
    project_key: string
    project_name: string
    output_title: string
    original_text: string
    status: string
  }[]
  conclusions: {
    project_key: string
    project_name: string
    relation: string
    basis_kind: string
    basis_no: string
    deliverable_no: string
    delivery_kind: string
    receipt: string
  }[]
  switch_attempts: {
    generation: number
    ts: string
    ok: boolean
    issues: string[]
  }[]
  audit: { ts: string; action: string; detail: string }[]
  pending: Record<string, string>
}

export type DeliveryActionResult = {
  ok: boolean
  message: string
  snapshot?: DeliverySnapshot
}

async function post(path: string, body: Record<string, unknown> = {}): Promise<DeliveryActionResult> {
  const response = await request(`/api/cooperation-delivery/${path}`, {
    method: 'POST',
    body: JSON.stringify(body),
  })
  return await response.json()
}

export async function loadDeliverySnapshot(): Promise<DeliverySnapshot> {
  const response = await request('/api/cooperation-delivery/snapshot')
  if (!response.ok) throw new Error('结题交付数据读取失败')
  return await response.json()
}

export const switchDelivery = () => post('switch')
export const rollbackDelivery = (reason: string) => post('rollback', { reason })
export const claimOriginal = (project_key: string, qualification: string, receipt: string) =>
  post('claim', { project_key, qualification, receipt })
export const registerDuplicate = (project_key: string, copy_no: string, sender: string, note = '') =>
  post('duplicates', { project_key, copy_no, sender, note })
export const concludeProject = (project_key: string, receipt = '') =>
  post('conclude', { project_key, receipt })
