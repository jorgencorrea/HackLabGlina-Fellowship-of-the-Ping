// Melhorias opcionais: tudo funciona sem JavaScript.

// Cronômetro: conta os segundos a partir do valor que o servidor mandou.
document.querySelectorAll("[data-cronometro]").forEach((el) => {
  let segundos = Number(el.dataset.cronometro);
  const mostrar = () => {
    el.textContent = `${Math.floor(segundos / 60)} min ${String(segundos % 60).padStart(2, "0")} s`;
  };
  mostrar();
  setInterval(() => { segundos += 1; mostrar(); }, 1000);
});

// País da residência fiscal: só aparece quando a pessoa responde "Não".
const blocoPais = document.querySelector("[data-pais-fiscal]");
if (blocoPais) {
  const radios = document.querySelectorAll('input[name="residente_fiscal_brasil"]');
  const atualizar = () => {
    const nao = [...radios].some((r) => r.checked && r.value === "nao");
    blocoPais.hidden = !nao;
  };
  radios.forEach((r) => r.addEventListener("change", atualizar));
  atualizar();
}
