import{a as e,n as t,t as n}from"./chunk-BneVvdWh.js";import{t as r}from"./iframe-fzGrvzof.js";var i=n((e=>{var t=Symbol.for(`react.transitional.element`);function n(e,n,r){var i=null;if(r!==void 0&&(i=``+r),n.key!==void 0&&(i=``+n.key),`key`in n)for(var a in r={},n)a!==`key`&&(r[a]=n[a]);else r=n;return n=r.ref,{$$typeof:t,type:e,key:i,ref:n===void 0?null:n,props:r}}e.jsx=n,e.jsxs=n})),a=n(((e,t)=>{t.exports=i()}));function o({label:e,loading:t=!1,variant:n=`primary`,size:r=`medium`,disabled:i=!1,onClick:a,onBlur:o,onMouseDown:l,onMouseUp:u,type:d=`button`,"aria-label":f}){let[p,m]=(0,s.useState)(!1),h=[`button`,n===`primary`?`button--primary`:`button--${n}`,`button--${r}`,p?`button--active`:``].filter(Boolean).join(` `),g=i||t,_=e=>{if(g){e.preventDefault();return}a?.(e)},v=e=>{g||m(!0),l?.(e)},y=e=>{m(!1),u?.(e)},b=e=>{m(!1),o?.(e)};return(0,c.jsxs)(`button`,{"aria-busy":t||void 0,"aria-label":f,className:h,disabled:g,onBlur:b,onClick:_,onMouseDown:v,onMouseUp:y,type:d,children:[(0,c.jsx)(`span`,{children:e}),t?(0,c.jsx)(`span`,{"aria-hidden":`true`,children:`Carregando...`}):null]})}var s,c,l=t((()=>{s=e(r(),1),c=a(),o.__docgenInfo={description:``,methods:[],displayName:`Button`,props:{label:{required:!0,tsType:{name:`string`},description:``},loading:{required:!1,tsType:{name:`boolean`},description:``,defaultValue:{value:`false`,computed:!1}},variant:{required:!1,tsType:{name:`union`,raw:`| 'primary'
| 'secondary'
| 'ghost'
| 'success'
| 'danger'
| 'warning'
| 'info'`,elements:[{name:`literal`,value:`'primary'`},{name:`literal`,value:`'secondary'`},{name:`literal`,value:`'ghost'`},{name:`literal`,value:`'success'`},{name:`literal`,value:`'danger'`},{name:`literal`,value:`'warning'`},{name:`literal`,value:`'info'`}]},description:``,defaultValue:{value:`'primary'`,computed:!1}},size:{required:!1,tsType:{name:`union`,raw:`'giant' | 'large' | 'medium' | 'small' | 'tiny'`,elements:[{name:`literal`,value:`'giant'`},{name:`literal`,value:`'large'`},{name:`literal`,value:`'medium'`},{name:`literal`,value:`'small'`},{name:`literal`,value:`'tiny'`}]},description:``,defaultValue:{value:`'medium'`,computed:!1}},disabled:{defaultValue:{value:`false`,computed:!1},required:!1},type:{defaultValue:{value:`'button'`,computed:!1},required:!1}}}})),u,d,f,p,m,h,g,_;t((()=>{l(),u=a(),d={title:`UI/Button`,component:o,tags:[`autodocs`],args:{label:`Salvar alteracoes`,variant:`primary`,size:`medium`,type:`button`,disabled:!1,loading:!1},argTypes:{label:{control:`text`,description:`Texto visivel do botao.`},variant:{control:`select`,options:[`primary`,`secondary`,`ghost`,`success`,`danger`,`warning`,`info`],description:`Define a variacao visual conforme o tema.`},size:{control:`select`,options:[`giant`,`large`,`medium`,`small`,`tiny`],description:`Define altura e tipografia do botao.`},type:{control:`radio`,options:[`button`,`submit`,`reset`],description:`Atributo nativo HTML do botao.`},disabled:{control:`boolean`,description:`Desabilita interacao e aplica estilo de estado inativo.`},loading:{control:`boolean`,description:`Desabilita o botao e exibe indicador de carregamento.`},"aria-label":{control:`text`,description:`Nome acessivel alternativo quando o label visual nao basta.`},onClick:{action:`clicked`,description:`Evento disparado ao clicar no botao.`},onBlur:{table:{disable:!0}},onMouseDown:{table:{disable:!0}},onMouseUp:{table:{disable:!0}}},parameters:{docs:{description:{component:`Componente de botao reutilizavel com variantes semanticas, tamanhos do tema, estados interativos e suporte basico de acessibilidade.`}}}},f={},p={render:()=>(0,u.jsxs)(`div`,{style:{display:`grid`,gridTemplateColumns:`repeat(3, minmax(0, max-content))`,gap:`1rem`,alignItems:`center`},children:[(0,u.jsx)(o,{label:`Primary`,variant:`primary`}),(0,u.jsx)(o,{label:`Secondary`,variant:`secondary`}),(0,u.jsx)(o,{label:`Ghost`,variant:`ghost`}),(0,u.jsx)(o,{label:`Success`,variant:`success`}),(0,u.jsx)(o,{label:`Danger`,variant:`danger`}),(0,u.jsx)(o,{label:`Warning`,variant:`warning`}),(0,u.jsx)(o,{label:`Info`,variant:`info`})]}),parameters:{controls:{disable:!0},docs:{description:{story:`Mostra todas as variantes visuais disponiveis no componente.`}}}},m={render:()=>(0,u.jsxs)(`div`,{style:{display:`flex`,gap:`1rem`,alignItems:`center`,flexWrap:`wrap`},children:[(0,u.jsx)(o,{label:`Giant`,size:`giant`}),(0,u.jsx)(o,{label:`Large`,size:`large`}),(0,u.jsx)(o,{label:`Medium`,size:`medium`}),(0,u.jsx)(o,{label:`Small`,size:`small`}),(0,u.jsx)(o,{label:`Tiny`,size:`tiny`})]}),parameters:{controls:{disable:!0}}},h={render:()=>(0,u.jsxs)(`div`,{style:{display:`flex`,gap:`1rem`,alignItems:`center`,flexWrap:`wrap`},children:[(0,u.jsx)(o,{label:`Default`}),(0,u.jsx)(o,{label:`Loading`,loading:!0}),(0,u.jsx)(o,{label:`Primary disabled`,disabled:!0}),(0,u.jsx)(o,{label:`Secondary disabled`,disabled:!0,variant:`secondary`}),(0,u.jsx)(o,{label:`Ghost disabled`,disabled:!0,variant:`ghost`})]}),parameters:{controls:{disable:!0},docs:{description:{story:`Documenta estados comuns do componente, incluindo o comportamento de disabled por variante e loading com aria-busy.`}}}},g={args:{label:`+`,"aria-label":`Adicionar item`},parameters:{docs:{description:{story:`Exemplo de uso com aria-label para manter um nome acessivel claro quando o conteudo visual e reduzido.`}}}},f.parameters={...f.parameters,docs:{...f.parameters?.docs,source:{originalSource:`{}`,...f.parameters?.docs?.source}}},p.parameters={...p.parameters,docs:{...p.parameters?.docs,source:{originalSource:`{
  render: () => <div style={{
    display: 'grid',
    gridTemplateColumns: 'repeat(3, minmax(0, max-content))',
    gap: '1rem',
    alignItems: 'center'
  }}>\r
      <Button label="Primary" variant="primary" />\r
      <Button label="Secondary" variant="secondary" />\r
      <Button label="Ghost" variant="ghost" />\r
      <Button label="Success" variant="success" />\r
      <Button label="Danger" variant="danger" />\r
      <Button label="Warning" variant="warning" />\r
      <Button label="Info" variant="info" />\r
    </div>,
  parameters: {
    controls: {
      disable: true
    },
    docs: {
      description: {
        story: 'Mostra todas as variantes visuais disponiveis no componente.'
      }
    }
  }
}`,...p.parameters?.docs?.source}}},m.parameters={...m.parameters,docs:{...m.parameters?.docs,source:{originalSource:`{
  render: () => <div style={{
    display: 'flex',
    gap: '1rem',
    alignItems: 'center',
    flexWrap: 'wrap'
  }}>\r
      <Button label="Giant" size="giant" />\r
      <Button label="Large" size="large" />\r
      <Button label="Medium" size="medium" />\r
      <Button label="Small" size="small" />\r
      <Button label="Tiny" size="tiny" />\r
    </div>,
  parameters: {
    controls: {
      disable: true
    }
  }
}`,...m.parameters?.docs?.source}}},h.parameters={...h.parameters,docs:{...h.parameters?.docs,source:{originalSource:`{
  render: () => <div style={{
    display: 'flex',
    gap: '1rem',
    alignItems: 'center',
    flexWrap: 'wrap'
  }}>\r
      <Button label="Default" />\r
      <Button label="Loading" loading />\r
      <Button label="Primary disabled" disabled />\r
      <Button label="Secondary disabled" disabled variant="secondary" />\r
      <Button label="Ghost disabled" disabled variant="ghost" />\r
    </div>,
  parameters: {
    controls: {
      disable: true
    },
    docs: {
      description: {
        story: 'Documenta estados comuns do componente, incluindo o comportamento de disabled por variante e loading com aria-busy.'
      }
    }
  }
}`,...h.parameters?.docs?.source}}},g.parameters={...g.parameters,docs:{...g.parameters?.docs,source:{originalSource:`{
  args: {
    label: '+',
    'aria-label': 'Adicionar item'
  },
  parameters: {
    docs: {
      description: {
        story: 'Exemplo de uso com aria-label para manter um nome acessivel claro quando o conteudo visual e reduzido.'
      }
    }
  }
}`,...g.parameters?.docs?.source}}},_=[`Playground`,`Variants`,`Sizes`,`States`,`Accessibility`]}))();export{g as Accessibility,f as Playground,m as Sizes,h as States,p as Variants,_ as __namedExportsOrder,d as default};