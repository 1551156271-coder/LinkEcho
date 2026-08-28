import { Writer } from "@/components/Writer";

export default function Home() {
  return (
    <main className="min-h-screen bg-stone-50 px-5 py-10 text-stone-900 sm:px-10">
      <section className="mx-auto max-w-4xl">
        <p className="mb-2 text-sm tracking-[0.24em] text-amber-800">LINKECHO · 朱自清文库</p>
        <h1 className="text-4xl font-semibold tracking-tight">让你的文字，遇见一段回声</h1>
        <p className="mt-3 max-w-2xl text-stone-600">先从朱自清作品中选择可参考的段落，再在保留原意的前提下完成润色。</p>
        <Writer />
      </section>
    </main>
  );
}
