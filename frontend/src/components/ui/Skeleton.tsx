export function MovieCardSkeleton() {
  return (
    <div className="overflow-hidden rounded-2xl border border-white/5 bg-[#14141C] animate-pulse">
      <div className="aspect-[2/3] w-full bg-zinc-800/70" />
      <div className="space-y-2.5 p-4">
        <div className="h-4 w-3/4 rounded bg-zinc-800" />
        <div className="h-3 w-1/2 rounded bg-zinc-800/70" />
      </div>
    </div>
  );
}

export function DashboardSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-28 rounded-2xl border border-white/5 bg-[#14141C]" />
        ))}
      </div>
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <div className="h-72 rounded-2xl border border-white/5 bg-[#14141C]" />
        <div className="h-72 rounded-2xl border border-white/5 bg-[#14141C]" />
      </div>
    </div>
  );
}
