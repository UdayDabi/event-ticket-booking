// One look per category: gradient + emoji used on cards and tickets.
export const THEME = {
  concert: { grad: "from-fuchsia-500 via-pink-500 to-orange-400", emoji: "🎸" },
  conference: { grad: "from-cyan-400 via-sky-500 to-indigo-600", emoji: "🎤" },
  sports: { grad: "from-emerald-400 via-green-500 to-lime-400", emoji: "🏏" },
  theatre: { grad: "from-amber-400 via-rose-500 to-purple-600", emoji: "🎭" },
};

export const themeOf = (category) => THEME[category] || THEME.concert;