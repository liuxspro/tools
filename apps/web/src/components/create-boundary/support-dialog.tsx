import { useEffect, useRef, useState } from "react";
import { ChevronDown, Heart, X } from "lucide-react";
import { cn } from "@/lib/utils";

interface SupportDialogProps {
  open: boolean;
  onClose: () => void;
}

interface QrItem {
  src: string;
  title: string;
  alt: string;
}

const SUPPORT_QR: QrItem = {
  src: "/support/zs.jpg",
  title: "微信赞赏",
  alt: "微信赞赏二维码",
};

const CONTACT_QRS: QrItem[] = [
  {
    src: "/support/WX.jpg",
    title: "微信",
    alt: "微信联系二维码",
  },
  {
    src: "/support/QQ.jpg",
    title: "QQ",
    alt: "QQ 联系二维码",
  },
];

export function SupportButton() {
  const [open, setOpen] = useState(false);
  return (
    <>
      <button
        type="button"
        onClick={() => setOpen(true)}
        aria-label="赞赏与联系"
        className="inline-flex items-center gap-1 text-xs text-muted-foreground transition-colors hover:text-foreground"
      >
        <Heart className="size-3.5" />
        <span className="hidden sm:inline">赞赏与联系</span>
      </button>
      <SupportDialog open={open} onClose={() => setOpen(false)} />
    </>
  );
}

export function SupportDialog({ open, onClose }: SupportDialogProps) {
  const closeRef = useRef<HTMLButtonElement | null>(null);
  const zoomCloseRef = useRef<HTMLButtonElement | null>(null);
  const [zoom, setZoom] = useState<QrItem | null>(null);
  const [section, setSection] = useState<"support" | "contact" | null>(
    "support",
  );

  useEffect(() => {
    if (!open) return;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    closeRef.current?.focus();
    return () => {
      document.body.style.overflow = previous;
    };
  }, [open]);

  useEffect(() => {
    if (open) {
      setSection("support");
    } else {
      setZoom(null);
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key !== "Escape") return;
      if (zoom) setZoom(null);
      else onClose();
    };
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open, onClose, zoom]);

  useEffect(() => {
    if (zoom) zoomCloseRef.current?.focus();
  }, [zoom]);

  if (!open) return null;

  const toggle = (key: "support" | "contact") => {
    setSection((prev) => (prev === key ? null : key));
  };

  return (
    <>
      <div
        className="fixed inset-0 z-50 grid place-items-center p-4"
        role="dialog"
        aria-modal="true"
        aria-labelledby="support-title"
      >
        <div
          className="absolute inset-0 bg-foreground/40"
          onClick={onClose}
          aria-hidden="true"
        />
        <div className="relative flex max-h-[86vh] w-full max-w-2xl flex-col overflow-hidden rounded-xl border bg-background shadow-xl">
          <div className="flex shrink-0 items-center justify-between border-b px-5 py-3">
            <h2 id="support-title" className="text-sm font-semibold">
              赞赏与联系
            </h2>
            <button
              ref={closeRef}
              type="button"
              onClick={onClose}
              aria-label="关闭"
              className="text-muted-foreground transition-colors hover:text-foreground"
            >
              <X className="size-4" />
            </button>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto px-5 py-4">
            <div className="overflow-hidden rounded-lg border">
              <section>
                <button
                  type="button"
                  onClick={() => toggle("support")}
                  aria-expanded={section === "support"}
                  aria-controls="support-panel-support"
                  className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition-colors hover:bg-accent/40"
                >
                  <span>
                    <span className="block text-xs font-semibold">赞赏</span>
                    <span className="mt-0.5 block text-[11px] text-muted-foreground">
                      如果这个工具帮到了你，欢迎微信扫码赞赏
                    </span>
                  </span>
                  <ChevronDown
                    className={cn(
                      "size-4 shrink-0 text-muted-foreground transition-transform duration-200",
                      section === "support" && "rotate-180",
                    )}
                  />
                </button>
                {section === "support" && (
                  <div
                    id="support-panel-support"
                    className="border-t bg-muted/20 px-4 py-4"
                  >
                    <QrCard
                      item={SUPPORT_QR}
                      onZoom={setZoom}
                      className="mx-auto w-full max-w-[360px]"
                    />
                  </div>
                )}
              </section>

              <section className="border-t">
                <button
                  type="button"
                  onClick={() => toggle("contact")}
                  aria-expanded={section === "contact"}
                  aria-controls="support-panel-contact"
                  className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left transition-colors hover:bg-accent/40"
                >
                  <span>
                    <span className="block text-xs font-semibold">
                      联系方式
                    </span>
                    <span className="mt-0.5 block text-[11px] text-muted-foreground">
                      如果遇到问题，可联系我 微信 / QQ
                    </span>
                  </span>
                  <ChevronDown
                    className={cn(
                      "size-4 shrink-0 text-muted-foreground transition-transform duration-200",
                      section === "contact" && "rotate-180",
                    )}
                  />
                </button>
                {section === "contact" && (
                  <div
                    id="support-panel-contact"
                    className="grid grid-cols-1 items-start gap-4 border-t bg-muted/20 px-4 py-4 sm:grid-cols-2"
                  >
                    {CONTACT_QRS.map((item) => (
                      <QrCard key={item.src} item={item} onZoom={setZoom} />
                    ))}
                  </div>
                )}
              </section>
            </div>
          </div>
        </div>
      </div>

      {zoom && (
        <div
          className="fixed inset-0 z-[60] grid place-items-center bg-foreground/80 p-4"
          onClick={() => setZoom(null)}
          role="dialog"
          aria-modal="true"
          aria-label={`${zoom.title}二维码大图`}
        >
          <button
            ref={zoomCloseRef}
            type="button"
            onClick={() => setZoom(null)}
            aria-label="关闭大图"
            className="absolute right-4 top-4 rounded-full bg-foreground/70 p-2 text-background transition-colors hover:bg-foreground"
          >
            <X className="size-5" />
          </button>
          <img
            src={zoom.src}
            alt={zoom.alt}
            onClick={(event) => event.stopPropagation()}
            className="max-h-[90vh] w-auto max-w-[92vw] rounded-lg bg-white object-contain shadow-2xl"
          />
        </div>
      )}
    </>
  );
}

function QrCard({
  item,
  onZoom,
  className,
}: {
  item: QrItem;
  onZoom: (item: QrItem) => void;
  className?: string;
}) {
  return (
    <figure
      className={cn(
        "flex flex-col rounded-lg border bg-background p-3",
        className,
      )}
    >
      <button
        type="button"
        onClick={() => onZoom(item)}
        aria-label={`查看${item.title}二维码大图`}
        className="group block w-full overflow-hidden rounded-md bg-white"
      >
        <img
          src={item.src}
          alt={item.alt}
          loading="lazy"
          className="block h-auto w-full transition-transform duration-200 group-hover:scale-[1.02]"
        />
      </button>
      <figcaption className="mt-2 text-center">
        <span className="block text-xs font-semibold">{item.title}</span>
        <span className="mt-0.5 block text-[10px] text-muted-foreground/80">
          点击放大
        </span>
      </figcaption>
    </figure>
  );
}
