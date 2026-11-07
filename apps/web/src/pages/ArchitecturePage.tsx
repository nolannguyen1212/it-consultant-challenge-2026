const SYSTEMS = ['Order system', 'Warehouse', 'Purchasing', 'Carrier', 'Supplier mailbox']
const MODULES = [
  { step: 'Join', name: 'Ingest', detail: 'Adapter per country checks every record; AI reads supplier emails' },
  { step: 'Join', name: 'Orders', detail: 'One timeline per order across all systems' },
  { step: 'Check', name: 'Risk', detail: 'Five rules with the settings of each country' },
  { step: 'Act', name: 'Actions', detail: 'Task for the store, new plan, update to the customer' },
]

export function ArchitecturePage() {
  return (
    <section className="architecture" data-testid="architecture">
      <h1>How Lookout works</h1>
      <p className="muted">A read-only control layer on top of each country's existing systems.</p>
      <div className="arch">
        <div className="arch-column outside">
          <h2>Simulator (demo only)</h2>
          <p className="muted">Plays the systems of Sweden, Denmark and Norway</p>
          {SYSTEMS.map((system) => (
            <div key={system} className="arch-box source-box">
              {system}
            </div>
          ))}
        </div>
        <div className="arch-arrow">HTTP ingest</div>
        <div className="arch-column product">
          <h2>Lookout API</h2>
          {MODULES.map((module) => (
            <div key={module.name} className={`arch-box step-${module.step.toLowerCase()}`}>
              <span className="arch-step">{module.step}</span>
              <strong>{module.name}</strong>
              <span>{module.detail}</span>
            </div>
          ))}
          <div className="arch-box database">Shared order database</div>
        </div>
        <div className="arch-arrow">JSON</div>
        <div className="arch-column">
          <h2>Users</h2>
          <div className="arch-box">Store delivery coordinator</div>
          <div className="arch-box">Customer-facing staff</div>
          <div className="arch-box">Management</div>
          <h2>Outside services</h2>
          <div className="arch-box outside-box">Gemini: reads email text only</div>
          <div className="arch-box outside-box">SMS gateway (outbox in the demo)</div>
        </div>
      </div>
      <ul className="principles">
        <li>The API holds no demo logic: real connectors would replace the simulator without changing it.</li>
        <li>AI assists, rules decide: every alert comes from a rule; every AI result is approved by a person.</li>
        <li>One solution, settings per country: cut-off times and lead times differ, the code does not.</li>
      </ul>
    </section>
  )
}
