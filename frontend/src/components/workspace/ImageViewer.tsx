import { ZoomIn, ZoomOut } from 'lucide-react'
import { useState } from 'react'
import { Button } from '@/components/ui/button'
import { Dialog, DialogContent, DialogTitle, DialogTrigger } from '@/components/ui/dialog'

/** box = x1, y1, x2, y2 as fractions of the photo. */
export interface Box { label: string; confidence: number; box: [number, number, number, number] }

function Annotated({ url, name, boxes }: { url: string; name: string; boxes: Box[] }) {
  return (
    <span className="relative block">
      <img src={url} alt={name} className="block w-full" />
      {boxes.map(({ label, confidence, box: [x1, y1, x2, y2] }, i) => (
        <span
          key={i}
          className="absolute border-2 border-red-500"
          style={{ left: `${x1 * 100}%`, top: `${y1 * 100}%`, width: `${(x2 - x1) * 100}%`, height: `${(y2 - y1) * 100}%` }}
        >
          <span className="absolute top-0 left-0 bg-red-500 px-1 text-[10px] whitespace-nowrap text-white">
            {label} {Math.round(confidence * 100)} %
          </span>
        </span>
      ))}
    </span>
  )
}

export function ImageViewer({ url, name, boxes = [] }: { url: string; name: string; boxes?: Box[] }) {
  const [zoom, setZoom] = useState(1)
  return (
    <Dialog onOpenChange={() => setZoom(1)}>
      <DialogTrigger asChild>
        <button type="button" className="block w-full overflow-hidden rounded-md border" aria-label={`Agrandir ${name}`}>
          <Annotated url={url} name={name} boxes={boxes} />
        </button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-4xl">
        <DialogTitle>{name}</DialogTitle>
        <div className="max-h-[70vh] overflow-auto">
          <div style={{ width: `${zoom * 100}%` }}>
            <Annotated url={url} name={name} boxes={boxes} />
          </div>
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
