import { BASE as API_BASE } from "../../lib/api";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { toast } from "sonner";
import { Sparkles } from "lucide-react";
import { api, errMsg } from "../../lib/api";
import { PageHead, QuietButton } from "../../components/glass";

const src = (u) => `${API_BASE}${u}`;

export default function StyleQuiz() {
  const { id } = useParams();
  const [d, setD] = useState(null);
  const [picks, setPicks] = useState([]);
  const [res, setRes] = useState(null);
  const [err, setErr] = useState("");
  useEffect(() => { api.get(`/families/${id}/quiz`).then((r) => setD(r.data)).catch((e) => setErr(errMsg(e))); }, [id]);
  const pick = async (bid) => {
    const next = [...picks, bid];
    setPicks(next);
    if (next.length === d.pairs.length) {
      try { setRes((await api.post(`/families/${id}/quiz`, { picks: next })).data); } catch (e) { toast.error(errMsg(e)); setPicks([]); }
    }
  };
  if (err) return <div className="rounded-2xl border border-red-200 bg-red-50 p-5 text-red-800" data-testid="quiz-error">{err}</div>;
  if (!d) return <div className="h-96 animate-pulse rounded-3xl bg-paper-2" />;
  const i = picks.length;
  return (
    <div className="space-y-6" data-testid="style-quiz">
      <PageHead eyebrow={res ? "Style quiz · result" : `Style quiz · ${Math.min(i + 1, d.pairs.length)} of ${d.pairs.length}`} title={res ? res.result.style : "Which room feels like home?"} testid="quiz-title">
        <Link to={`/families/${id}`}><QuietButton data-testid="quiz-back">Back to family</QuietButton></Link>
      </PageHead>
      {res ? (
        <div className="grid gap-5 md:grid-cols-[1.2fr_1fr]" data-testid="quiz-result">
          <img src={src(res.style_img)} alt={res.result.style} className="aspect-[4/3] w-full rounded-[28px] object-cover" />
          <div className="glass space-y-3 rounded-[28px] p-6"><Sparkles className="h-6 w-6 text-brass" />
            <div className="eyebrow" data-testid="quiz-level">{res.result.level} level</div>
            <p className="font-serif text-2xl" data-testid="quiz-reason">{res.result.reason}</p>
            <QuietButton onClick={() => { setPicks([]); setRes(null); }} data-testid="quiz-again">Take it again</QuietButton></div>
        </div>
      ) : i >= d.pairs.length ? <div className="h-64 animate-pulse rounded-[28px] bg-paper-2" data-testid="quiz-scoring" /> : (
        <div className="grid gap-4 sm:grid-cols-2" data-testid={`quiz-pair-${i}`}>{d.pairs[i].map((x, k) => (
          <button key={x.board_id} type="button" onClick={() => pick(x.board_id)} className="group overflow-hidden rounded-[28px] border border-sand bg-white text-left transition-transform hover:-translate-y-0.5" data-testid={`quiz-pick-${i}-${k}`}>
            <img src={src(x.img)} alt={x.name} className="aspect-[4/3] w-full object-cover" /><div className="p-4 font-semibold">{x.name}</div></button>))}</div>
      )}
      {d.result && !res && <p className="text-sm text-ink/60" data-testid="quiz-saved">Last result: {d.result.level} · {d.result.style}</p>}
    </div>
  );
}
