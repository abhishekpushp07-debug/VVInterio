export const DemoChip = ({ className = "", testid = "demo-chip" }) => (
  <span className={`inline-flex items-center rounded-full border border-[#E7B9C4] bg-[#FBEFF2] px-2 py-0.5 text-[10px] font-bold uppercase tracking-[0.16em] text-[#8A2C44] ${className}`} data-testid={testid} title="Demo record — never sends real messages; excluded from Owner reports unless Include demo is on">DEMO</span>
);
