import { useNavigate, useParams } from 'react-router-dom'
import { EmptyState } from '@/components/EmptyState'
import { AuditTimeline } from '@/components/review/AuditTimeline'
import { DemoModeMenu } from '@/components/review/DemoModeMenu'
import { DocumentRequestPanel } from '@/components/review/DocumentRequestPanel'
import { ReviewPanel } from '@/components/review/ReviewPanel'
import { AttachmentViewer } from '@/components/workspace/AttachmentViewer'
import { ClaimHeader } from '@/components/workspace/ClaimHeader'
import { ClaimTabs } from '@/components/workspace/ClaimTabs'
import { DeclaredIncident } from '@/components/workspace/DeclaredIncident'
import { Skeleton } from '@/components/ui/skeleton'
import { useClaim } from '@/hooks/useClaim'
import { useSession } from '@/lib/session'

export default function WorkspacePage() {
  const { id = '' } = useParams()
  const navigate = useNavigate()
  const claim = useClaim(id)
  const user = useSession().data?.user
  const client = user?.role === 'client'

  if (claim.isPending) return <Skeleton className="h-96 w-full" />
  if (claim.isError)
    return (
      <div className="space-y-2">
        <EmptyState message={`Impossible de charger le dossier ${id}.`} action="Réessayer" onAction={() => claim.refetch()} />
        <button type="button" className="text-sm text-primary underline" onClick={() => navigate('/')}>Retour à la file</button>
      </div>
    )

  const detail = claim.data
  const closed = detail.summary.status === 'closed'
  return (
    <div className="space-y-4">
      <ClaimHeader detail={detail} client={client} actions={client ? undefined : <DemoModeMenu claimId={id} disabled={closed || user?.role === 'agent'} />} />
      {/* key: reset tabs and previews when moving to another claim */}
      <div key={id} className="grid gap-4 lg:grid-cols-[17rem_minmax(0,1fr)] 2xl:grid-cols-[18rem_minmax(0,1fr)_19rem]">
        <div className="space-y-4">
          <AttachmentViewer attachments={detail.attachments} evidences={detail.store.evidences} />
          <DeclaredIncident claim={detail.claim} />
        </div>
        <ClaimTabs detail={detail} client={client} />
        <aside aria-label="Revue" className="space-y-4 lg:col-span-2 2xl:col-span-1">
          {!closed && detail.document_request && (
            <DocumentRequestPanel key={detail.document_request.id} claimId={id} request={detail.document_request}
              client={client} reviewer={user?.role === 'reviewer'} />
          )}
          {!client && <ReviewPanel claimId={id} closed={closed} canConfirm={detail.decision.coverage_decision !== 'undetermined'} />}
          <AuditTimeline events={detail.audit} />
        </aside>
      </div>
    </div>
  )
}
