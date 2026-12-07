/* Scroll reveal for the menu cards.
 *
 * Progressive enhancement: the cards are fully visible without this file, and it
 * only opts them into the animation after it has loaded. Motion is skipped when
 * the user asked for reduced motion, so nothing ever animates uninvited.
 */

(function () {
  const cards = document.querySelectorAll(".card");
  if (!cards.length) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  if (!("IntersectionObserver" in window)) return;

  const observer = new IntersectionObserver(
    (entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("in");
        observer.unobserve(entry.target);
      });
    },
    { rootMargin: "0px 0px -60px 0px", threshold: 0.05 },
  );

  cards.forEach((card, i) => {
    card.classList.add("reveal");
    // Stagger by position, but cap it: the last card in a long grid should not
    // wait a second for its turn.
    card.style.transitionDelay = `${Math.min(i * 55, 260)}ms`;
    observer.observe(card);
  });
})();
