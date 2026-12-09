import { ZoomIn, ZoomOut } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogTitle, DialogTrigger } from '@/components/ui/dialog'

export function ImageViewer({ url, name }: { url: string; name: string }) {
  const [zoom, setZoom] = useState(1)
  return (
    <Dialog onOpenChange={() => setZoom(1)}>
      <DialogTrigger asChild>
        <button type="button" className="block w-full overflow-hidden rounded-md border" aria-label={`Agrandir ${name}`}>
          <img src={url} alt={name} className="w-full" />
        </button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-4xl">
        <DialogTitle>{name}</DialogTitle>
        <div className="max-h-[70vh] overflow-auto">
          <img src={url} alt={name} className="max-w-none" style={{ width: `${zoom * 100}%` }} />
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="icon" aria-label="Zoom arrière" disabled={zoom <= 1} onClick={() => setZoom(zoom - 0.5)}><ZoomOut /></Button>
          <Button variant="outline" size="icon" aria-label="Zoom avant" disabled={zoom >= 4} onClick={() => setZoom(zoom + 0.5)}><ZoomIn /></Button>
          <span className="text-sm tabular-nums">{Math.round(zoom * 100)} %</span>
        </div>
      </DialogContent>
    </Dialog>
  )
}
