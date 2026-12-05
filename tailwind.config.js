/** Thème du portail (palette brun / or). Construit avec : npm run css */
module.exports = {
  content: ["./portail/templates/**/*.html", "./portail/**/*.py"],
  theme: {
    extend: {
      colors: {
        brun: "#332821", creme: "#FAF7F2", ligne: "#EFE6DC", muted: "#6E5646",
        or: "#A87A26", vert: "#2F5E35", vertclair: "#E3EFE0",
        rouge: "#9A3521", rougeclair: "#F8E1DA", ambre: "#8A5A00", ambreclair: "#FDECC2",
      },
      fontFamily: {
        sans: ['"DM Sans"', "system-ui", "sans-serif"],
        display: ["Fraunces", "Georgia", "serif"],
      },
    },
  },
  plugins: [],
};
