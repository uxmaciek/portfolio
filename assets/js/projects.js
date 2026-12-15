/*
  Projekty w karuzeli (kolejność = kolejność na stronie).
  - title / role: podpis pokazywany po najechaniu (desktop) / stuknięciu (mobile)
  - url: strona projektu — kafelek otwiera ją w nowej karcie
  - poster: statyczna okładka (WebP 1280×720) — główny widok aplikacji, ładowana ze stroną
  - video: animacja (H.264 + AV1, 1280×720, 60 fps) — pobierana dopiero po najechaniu / stuknięciu;
           pierwsza klatka musi być taka sama jak poster. Bez pól = jasny placeholder.
*/
window.PROJECTS = [
  { title: "Techni Schools", role: "Graphic Design Teacher", url: "https://technischools.com/",
    poster: "covers/techni-schools.webp", m: "covers/techni-schools-m",
    video: { mp4: "covers/techni-schools.mp4", av1: "covers/techni-schools-av1.mp4" } },
  { title: "TUTAY", role: "Product Designer", url: "https://tutay.pl/",
    poster: "covers/tutay.webp", m: "covers/tutay-m",
    video: { mp4: "covers/tutay.mp4", av1: "covers/tutay-av1.mp4" } },
  { title: "Bankier Notowania", role: "Web Design, UI&UX Design", url: "https://www.bankier.pl/gielda",
    poster: "covers/bankier-notowania.webp", m: "covers/bankier-notowania-m",
    video: { mp4: "covers/bankier-notowania.mp4", av1: "covers/bankier-notowania-av1.mp4" } },
  { title: "Bankier Smart", role: "Web Design, UI&UX Design", url: "https://www.bankier.pl/smart",
    poster: "covers/bankier-smart.webp", m: "covers/bankier-smart-m",
    video: { mp4: "covers/bankier-smart.mp4", av1: "covers/bankier-smart-av1.mp4" } },
  { title: "BrandSnag", role: "Branding, ReDesign", url: "https://brandsnag.com/",
    poster: "covers/brandsnag.webp", m: "covers/brandsnag-m",
    video: { mp4: "covers/brandsnag.mp4", av1: "covers/brandsnag-av1.mp4" } },
  { title: "Puls Biznesu", role: "Web Design, UI&UX Design", url: "https://www.pb.pl/",
    poster: "covers/puls-biznesu.webp", m: "covers/puls-biznesu-m",
    video: { mp4: "covers/puls-biznesu.mp4", av1: "covers/puls-biznesu-av1.mp4" } },
  { title: "InfoShare Academy", role: "UI&UX Lecturer", url: "https://infoshareacademy.com/",
    poster: "covers/infoshare-academy.webp", m: "covers/infoshare-academy-m",
    video: { mp4: "covers/infoshare-academy.mp4", av1: "covers/infoshare-academy-av1.mp4" } },
  { title: "Puls Biznesu Konferencje", role: "Web Design, UI&UX Design", url: "https://www.pb.pl/konferencje/",
    poster: "covers/pb-konferencje.webp", m: "covers/pb-konferencje-m",
    video: { mp4: "covers/pb-konferencje.mp4", av1: "covers/pb-konferencje-av1.mp4" } },
  { title: "CareTailor", role: "Web Design, UI&UX Design", url: "https://www.caretailor.co.uk/",
    poster: "covers/caretailor.webp", m: "covers/caretailor-m",
    video: { mp4: "covers/caretailor.mp4", av1: "covers/caretailor-av1.mp4" } },
  { title: "NurseTy", role: "Web Design, UI&UX Design", url: "https://nursety.com/",
    poster: "covers/nursety.webp", m: "covers/nursety-m",
    video: { mp4: "covers/nursety.mp4", av1: "covers/nursety-av1.mp4" } },
];
