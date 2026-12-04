// Acordeón de proyectos: al elegir una carpeta, se abre y las demás se cierran.
document.querySelectorAll(".fold .tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".fold").forEach((fold) => {
      const isOpen = fold === tab.parentElement;
      fold.classList.toggle("open", isOpen);
      fold.querySelector(".tab").setAttribute("aria-expanded", isOpen);
    });
  });
});
