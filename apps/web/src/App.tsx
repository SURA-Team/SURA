import "./App.css";
import { Button } from "./app/components/ui/button/button";

function App() {
  const appTitle = import.meta.env.VITE_APP_TITLE || "SURA Frontend";
  const apiBaseUrl =
    import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";
  const appEnv = import.meta.env.VITE_APP_ENV || "development";

  return (
    <main className="app-shell">
      <section className="hero-card">
        <p className="eyebrow">Frontend configurado</p>
        <h1>{appTitle}</h1>
        <p className="lead">
          Build com Vite, scripts de desenvolvimento e preview definidos,
          variaveis de ambiente padronizadas e saida configurada em
          <code>dist/build</code>.
        </p>
      </section>

      <section className="grid">
        <article className="info-card">
          <h2>Ferramenta de build</h2>
          <p>Vite com React e TypeScript.</p>
        </article>

        <article className="info-card">
          <h2>Scripts disponiveis</h2>
          <ul>
            <li>
              <code>npm run dev</code>
            </li>
            <li>
              <code>npm run build</code>
            </li>
            <li>
              <code>npm run preview</code>
            </li>
          </ul>
        </article>

        <article className="info-card">
          <h2>Ambiente ativo</h2>
          <p>{appEnv}</p>
        </article>

        <article className="info-card">
          <h2>API base</h2>
          <p>{apiBaseUrl}</p>
        </article>
      </section>

      <Button
        label="Testar botão"
        variant="primary"
        size="large"
        type="submit"
        aria-label="Botão de teste"
        disabled={true}
        onClick={() => {
          console.log("Botão clicado");
          alert("Botão funcionando!");
        }}
      />
    </main>
  );
}

export default App;
