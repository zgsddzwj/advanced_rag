export default function TypingIndicator() {
  return (
    <div className="flex justify-start">
      <div
        role="status"
        aria-label="正在生成回答"
        className="bg-white dark:bg-slate-900 rounded-2xl rounded-bl-md border border-gray-100 dark:border-slate-700 px-5 py-4 shadow-sm transition-colors"
      >
        <div className="flex gap-1.5 motion-safe:animate-bounce" aria-hidden="true">
          <span className="w-2 h-2 bg-gray-300 dark:bg-slate-600 rounded-full animate-bounce motion-reduce:animate-none" style={{ animationDelay: '0ms' }} />
          <span className="w-2 h-2 bg-gray-300 dark:bg-slate-600 rounded-full animate-bounce motion-reduce:animate-none" style={{ animationDelay: '150ms' }} />
          <span className="w-2 h-2 bg-gray-300 dark:bg-slate-600 rounded-full animate-bounce motion-reduce:animate-none" style={{ animationDelay: '300ms' }} />
        </div>
      </div>
    </div>
  )
}
