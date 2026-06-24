import { LANGUAGES } from "../i18n";
import { useLanguage } from "../LanguageContext";

export default function LanguageSelect() {
  const { setLang } = useLanguage();

  return (
    <div className="min-h-screen bg-app p-4 flex flex-col items-center justify-center gap-3">
      <h1 className="text-xl font-bold text-white mb-4 text-center">Выберите язык / Tilni tanlang</h1>
      <div className="w-full max-w-sm flex flex-col gap-4">
        {LANGUAGES.map((l) => (
          <button
            key={l.code}
            onClick={() => setLang(l.code)}
            className="bg-surface border border-border text-white rounded-xl py-6 text-xl font-semibold flex items-center justify-center gap-3 active:scale-[0.98] transition-transform"
          >
            <span className="text-3xl">{l.flag}</span>
            {l.name}
          </button>
        ))}
      </div>
    </div>
  );
}
