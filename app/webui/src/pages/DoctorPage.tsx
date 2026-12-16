import { useState } from "react";
import {
  ArrowsClockwise,
  CheckCircle,
  ClockCounterClockwise,
  FirstAidKit,
  GlobeSimple,
  ImageBroken,
  ShieldPlus,
  Warning,
  Wrench,
} from "@phosphor-icons/react";
import { api } from "../api";
import Button from "../components/Button";

export default function DoctorPage() {
  const [busy, setBusy] = useState("");
  const [result, setResult] = useState<{ ok: boolean; msg: string } | null>(null);

  const run = async (id: string, fn: () => Promise<{ ok: boolean; msg: string }>) => {
    setBusy(id);
    setResult(null);
    const r = await fn();
    setResult(r);
    setBusy("");
  };

  const cards = [
    {
      id: "net",
      icon: GlobeSimple,
      title: "Chữa lỗi Mạng & Gỡ Proxy chết sau VPN",
      desc: "Tự phát hiện cổng Proxy 127.0.0.1 đã ngừng phản hồi gây mất mạng toàn máy (giữ nguyên nếu VPN/Proxy đang chạy thật), flush DNS & kiểm tra HTTPS 1.1.1.1.",
      btn: "Chẩn đoán & Sửa mạng",
      fn: () => api.doctor_network(),
    },
    {
      id: "icon",
      icon: ImageBroken,
      title: "Chữa lỗi Icon trắng & Làm mới Explorer",
      desc: "Tái tạo sạch tệp IconCache / ThumbCache bị hỏng và khởi động lại mượt thanh Taskbar & File Explorer.",
      btn: "Tái tạo Icon Cache",
      fn: () => api.doctor_icon(),
    },
    {
      id: "wu",
      icon: ArrowsClockwise,
      title: "Sửa kẹt chuỗi dịch vụ Windows Update",
      desc: "Khởi động lại sạch theo đúng thứ tự chuẩn Microsoft: cryptSvc → BITS → wuauserv.",
      btn: "Làm mới Windows Update",
      fn: () => api.doctor_wu(),
    },
    {
      id: "chk",
      icon: ShieldPlus,
      title: "Kiểm tra nhanh toàn vẹn Windows (DISM)",
      desc: "Kiểm tra chỉ đọc trong vài giây xem kho hệ thống Windows có bị hỏng tệp hệ điều hành hay không.",
      btn: "Kiểm tra nhanh",
      fn: () => api.doctor_sfc(false),
    },
    {
      id: "rep",
      icon: Wrench,
      title: "Quét & Tự vá sâu hệ thống (DISM + SFC)",
      desc: "Tự tải bản vá chuẩn từ Windows Update và sửa chữa mọi tệp hệ thống bị lỗi (mất 2–5 phút).",
      btn: "Chạy tự vá sâu",
      fn: () => api.doctor_sfc(true),
    },
    {
      id: "rp",
      icon: ClockCounterClockwise,
      title: "Tạo điểm khôi phục (Restore Point)",
      desc: "Chụp một mốc khôi phục hệ thống an toàn cho ổ C: trước khi cài phần mềm hoặc tinh chỉnh sâu.",
      btn: "Tạo Restore Point",
      fn: () => api.doctor_restore_point(),
    },
  ];

  return (
    <div className="vx-page flex flex-col gap-5">
      <section className="vx-card vx-card-pad vx-rise rounded-3xl">
        <div className="flex items-center gap-2.5">
          <FirstAidKit size={22} weight="fill" className="shrink-0 text-accent" />
          <h1 className="text-[18px] font-semibold tracking-tight text-foreground sm:text-xl">
            Bác Sĩ Tự Chữa Lỗi Windows 1 Chạm
          </h1>
        </div>
        <p className="mt-1.5 text-[13.5px] text-foreground/60">
          Khắc phục nhanh các sự cố phổ biến nhất trên Windows 10/11 hoàn toàn bằng API & công cụ gốc của Microsoft, an toàn tuyệt đối.
        </p>
        {result && (
          <div
            className={`mt-4 flex items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-medium ${
              result.ok ? "vx-pill-ok" : "vx-pill-warn"
            }`}
          >
            {result.ok ? <CheckCircle size={18} weight="fill" className="shrink-0" /> : <Warning size={18} weight="fill" className="shrink-0" />}
            <span>{result.msg}</span>
          </div>
        )}
      </section>

      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {cards.map((c) => {
          const IconComp = c.icon;
          return (
            <section key={c.id} className="vx-card vx-rise flex flex-col justify-between rounded-2xl p-5">
              <div>
                <div className="flex items-center gap-3">
                  <span className="vx-pill-ok flex size-9 shrink-0 items-center justify-center rounded-xl">
                    <IconComp size={20} weight="fill" />
                  </span>
                  <h3 className="text-[14.5px] leading-snug font-semibold text-foreground">{c.title}</h3>
                </div>
                <p className="mt-2.5 text-xs leading-relaxed text-foreground/60">{c.desc}</p>
              </div>
              <div className="mt-4 pt-2">
                <Button
                  variant="secondary"
                  size="sm"
                  loading={busy === c.id}
                  disabled={Boolean(busy && busy !== c.id)}
                  onClick={() => run(c.id, c.fn)}
                >
                  {c.btn}
                </Button>
              </div>
            </section>
          );
        })}
      </div>
    </div>
  );
}
