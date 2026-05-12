

document.addEventListener('DOMContentLoaded', function() {
  
  const mainContainer = document.getElementById('main-content');
  if (!mainContainer) return;

  
  try {
    var __rawIsAdmin = document.body && document.body.getAttribute && document.body.getAttribute('data-is-admin');
    if (typeof __rawIsAdmin !== 'undefined' && __rawIsAdmin !== null) {
      try { window.IS_ADMIN = JSON.parse(__rawIsAdmin); }
      catch(e) { window.IS_ADMIN = (__rawIsAdmin === 'true'); }
    } else {
      window.IS_ADMIN = false;
    }
  } catch(e) { window.IS_ADMIN = false; }

  
  
  var __lastLoadedUrl = null;
  var __lastLoadedTs = 0;

  function carregarConteudo(url) {
    console.log('[carregarConteudo] URL solicitada:', url);
    
    try {
      if (typeof url === 'string') {
        try {
          var tmp = url.split('?')[0];
          var qs = url.indexOf('?') !== -1 ? url.split('?')[1] : '';
          if ((tmp.indexOf('/conteudo/atividades') !== -1) && qs.indexOf('filter=provas') !== -1) {
            url = '/conteudo/provas';
            console.log('[carregarConteudo] Normalizado para:', url);
          }
        } catch(e) {  }
      }
    } catch(e) {}
    
    try {
      var now = Date.now();
      if (url === __lastLoadedUrl && (now - __lastLoadedTs) < 700) {
        console.log('[carregarConteudo] Ignorando fetch duplicado para:', url);
        return;
      }
    } catch(e) {  }
    const container = mainContainer;
    
    container.innerHTML = '<p>Carregando...</p>';
    return fetch(url, { headers: { 'X-Requested-With': 'XMLHttpRequest' }, credentials: 'same-origin' })
      .then(response => {
        if (!response.ok) throw new Error('Erro na resposta: ' + response.status);
        return response.text();
      })
      .then(html => {
        
        container.innerHTML = html;

        
        
        
        try {
          var scripts = Array.prototype.slice.call(container.querySelectorAll('script'));
          scripts.forEach(function(oldScript){
            try {
              var s = document.createElement('script');
              
              if (oldScript.type) s.type = oldScript.type;
              if (oldScript.src) {
                
                s.src = oldScript.src;
                s.async = false;
              } else {
                
                s.textContent = oldScript.textContent || oldScript.innerText || '';
              }
              document.head.appendChild(s);
            } catch(ex) { console.error('Erro ao executar script injetado:', ex); }
            try { oldScript.parentNode && oldScript.parentNode.removeChild(oldScript); } catch(e) {}
          });
        } catch(e) { console.error('Erro ao processar scripts do fragmento:', e); }
        __lastLoadedUrl = url;
        __lastLoadedTs = Date.now();
        
        try {
          if (typeof url !== 'undefined' && url.indexOf('/trabalhos') !== -1) {
            const trabalhosContainer = container.querySelector('.trabalhos-container') || container;
            const hasItem = trabalhosContainer.querySelector('.trabalhos-grid .content-item, .trabalhos-grid article, .content-item.trabalho, .content-item');
            const alreadyNoResults = trabalhosContainer.querySelector('.no-results');
            if (!hasItem && !alreadyNoResults) {
              const no = document.createElement('div');
              no.className = 'no-results';
              no.style.padding = '18px 0';
              no.style.color = '#334155';
              no.innerHTML = '<p style="margin:0; font-weight:800;">Nenhum Resultado Encontrado</p><p style="margin:6px 0 0 0; color:#64748b;">Tente outro filtro ou limpe o filtro para ver todos os trabalhos.</p>';
              const grid = trabalhosContainer.querySelector('.trabalhos-grid');
              if (grid && grid.parentNode) grid.parentNode.insertBefore(no, grid.nextSibling);
              else trabalhosContainer.appendChild(no);
            }
          }
        } catch(e) { console.error('Erro ao verificar resultados de trabalhos:', e); }
        
        container.querySelectorAll && container.querySelectorAll('.content-header').forEach(bindHeader);
        
        bindCards(container);
        
        try { syncHeroFromTopbar(); } catch(e) {}
      })
      .catch(err => {
        console.error(err);
        container.innerHTML = '<p style="color:crimson">Erro ao carregar conteúdo.</p>';
        
        throw err;
      });
  }

  
  function updateAvatarDom(avatarUrl) {
    if (!avatarUrl) return;
    try {
      console.log('[avatar] updateAvatarDom called with', avatarUrl);
      function forceImgReload(img, url) {
        try {
          var parent = img.parentNode;
          var clone = img.cloneNode(false);
          clone.src = url;
          try { clone.alt = img.alt; } catch(e){}
          try { clone.className = img.className; } catch(e){}
          parent.replaceChild(clone, img);
        } catch(e) {
          try { img.src = url; } catch(e) {}
        }
      }
      
      document.querySelectorAll('.user-bubble img, .account-avatar img, img[alt="avatar"]').forEach(function(img){
        try { forceImgReload(img, avatarUrl); } catch(e) {}
      });
      
      document.querySelectorAll('.user-bubble, .account-avatar').forEach(function(el){
        try {
          if (el.querySelector && el.querySelector('img')) return;
          el.style.backgroundImage = 'url("' + avatarUrl + '")';
          el.style.backgroundSize = 'cover';
          el.style.backgroundPosition = 'center';
          if (el.classList && el.classList.contains('user-bubble')) el.textContent = '';
        } catch(e) {}
      });
      
      document.querySelectorAll('.settings-card.settings-avatar img').forEach(function(img){ try { forceImgReload(img, avatarUrl); } catch(e) {} });
      
      document.querySelectorAll('img').forEach(function(img){
        try {
          var s = img.getAttribute('src') || '';
          if (s.indexOf('/avatar/') !== -1 || s.indexOf('/uploads/avatars/') !== -1) {
            forceImgReload(img, avatarUrl);
          }
        } catch(e) {}
      });
    } catch(e) { console.error('[avatar] updateAvatarDom error', e); }
  }

  
  function updateUserNameDom(newName) {
    try {
      if (!newName) return;
      
      document.querySelectorAll('.user-meta').forEach(function(el){
        try {
          var small = el.querySelector('small');
          var smallHtml = small ? '<br>' + small.outerHTML : '';
          el.innerHTML = (newName || 'Usuário') + smallHtml;
        } catch(e) {}
      });

      
      document.querySelectorAll('.account-name').forEach(function(el){ try{ el.textContent = newName; }catch(e){} });
      document.querySelectorAll('.account-body .account-name').forEach(function(el){ try{ el.textContent = newName; }catch(e){} });

      
      var h2 = document.querySelector('#main-content .hero-inner h2');
      if (h2) {
        try { h2.innerHTML = 'Olá, ' + (newName || 'Usuário'); } catch(e) {}
      }

      
      document.querySelectorAll('.user-bubble').forEach(function(el){
        try {
          if (el.querySelector && el.querySelector('img')) return;
          el.textContent = (newName && newName.charAt(0)) ? newName.charAt(0) : 'U';
        } catch(e) {}
      });
    } catch(e) { console.error('[user] updateUserNameDom error', e); }
  }

  
  function syncHeroFromTopbar() {
    try {
      var top = document.querySelector('.user-meta');
      if (!top) return;
      
      var nameText = '';
      try {
        var small = top.querySelector('small');
        
        var nodes = Array.prototype.slice.call(top.childNodes || []);
        if (nodes.length) {
          for (var i=0;i<nodes.length;i++){
            var n = nodes[i];
            if (n.nodeType === Node.TEXT_NODE) { nameText = (n.textContent || '').trim(); break; }
            if (n.nodeType === Node.ELEMENT_NODE && n.tagName.toLowerCase() !== 'small') { nameText = (n.textContent || '').trim(); break; }
          }
        }
        if (!nameText) nameText = top.textContent.split('\n')[0].trim();
      } catch(e){ nameText = (top.textContent||'').split('\n')[0].trim(); }
      if (nameText && nameText !== 'Usuário' && nameText !== '') {
        updateUserNameDom(nameText);
      }
    } catch(e) { }
  }
  
  
  window.carregarConteudo = carregarConteudo;

  
  function clearActive() {
    document.querySelectorAll('.nav-item.active').forEach(function(b) {
      b.classList.remove('active');
      b.setAttribute('aria-pressed', 'false');
    });
  }

  function setActive(btn) {
    if (!btn) return;
    clearActive();
    btn.classList.add('active');
    btn.setAttribute('aria-pressed', 'true');
  }

  
  document.querySelectorAll('.nav-item').forEach(function(btn) {
    
    function addPressing() { btn.classList.add('pressing'); }
    function removePressing() { btn.classList.remove('pressing'); }

    
    if (window.PointerEvent) {
      btn.addEventListener('pointerdown', addPressing);
      btn.addEventListener('pointerup', removePressing);
      btn.addEventListener('pointerleave', removePressing);
    } else {
      btn.addEventListener('mousedown', addPressing);
      btn.addEventListener('mouseup', removePressing);
      btn.addEventListener('mouseleave', removePressing);
      btn.addEventListener('touchstart', addPressing, {passive: true});
      btn.addEventListener('touchend', removePressing);
    }
    btn.addEventListener('blur', removePressing);

    
    btn.addEventListener('click', function(e) {
      e.preventDefault();
      setActive(btn);
      const href = btn.getAttribute('href');
      const chave = href.replace(/^\
      carregarConteudo('/conteudo/' + chave);
    });
  });

  
  function bindCards(root) {
    root = root || document;
    root.querySelectorAll && root.querySelectorAll('.card').forEach(function(card){
      
      if (card.dataset.bound === '1') return;
      
      card.dataset.bound = '1';
      
      card.addEventListener('click', function(e){
        try {
          var dataHref = card.getAttribute('data-href');
          var href = card.getAttribute('href');
          var target = dataHref || href;
          var isAjax = (card.getAttribute('data-ajax') === '1') || (target && target.indexOf('/conteudo/') === 0);

          
          if (e.ctrlKey || e.metaKey || e.shiftKey || e.button === 1) return;

          if (!target) return;

          if (isAjax) {
            e.preventDefault();
            carregarConteudo(target);
            
            try {
              var parent = card.closest('.cards-grid') || document;
              parent.querySelectorAll && parent.querySelectorAll('.card.active, .card[aria-pressed="true"]').forEach(function(c){ c.classList.remove('active'); c.setAttribute('aria-pressed','false'); });
              card.classList.add('active'); card.setAttribute('aria-pressed','true');
              
              try {
                if (target.indexOf('/conteudo/atividades') === 0) {
                  var nav = document.querySelector('.nav-item[href="/atividades"]'); if (nav) setActive(nav);
                } else if (target.indexOf('/conteudo/reunioes') === 0) {
                  var nav = document.querySelector('.nav-item[href="/reunioes"]'); if (nav) setActive(nav);
                } else if (target.indexOf('/conteudo/divulgacao') === 0) {
                  var nav = document.querySelector('.nav-item[href="/divulgacao"]'); if (nav) setActive(nav);
                } else if (target.indexOf('/conteudo/eventos') === 0) {
                  var nav = document.querySelector('.nav-item[href="/eventos"]'); if (nav) setActive(nav);
                } else if (target.indexOf('/conteudo/aula') === 0) {
                  var nav = document.querySelector('.nav-item[href="/aula"]'); if (nav) setActive(nav);
                } else if (target.indexOf('/conteudo/inicio') === 0) {
                  var nav = document.querySelector('.nav-item[href="/inicio"]'); if (nav) setActive(nav);
                }
              } catch(e){}
            } catch(e){}
          } else {
            
            return;
          }
        } catch(ex) { console.warn('Erro no click do card padronizado:', ex); }
      });
      card.addEventListener('keypress', function(e){ if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); card.click(); } });
    });
  }

  
  bindCards(document);
  try { syncHeroFromTopbar(); } catch(e) {}

  
  (function initActiveFromPath() {
    const path = window.location.pathname.replace(/^\
    if (path) {
      const selector = '.nav-item[href="/' + path + '"]';
      const el = document.querySelector(selector);
      if (el) setActive(el);
    }
    
    try {
      var params = new URLSearchParams(window.location.search);
      var tipo = params.get('tipo');
      var materia = params.get('materia');
      if (tipo) {
        
        var sel = '.card[data-href*="tipo=' + encodeURIComponent(tipo) + '"], .card[href*="tipo=' + encodeURIComponent(tipo) + '"]';
        var c = document.querySelector(sel);
        if (c) { c.classList.add('active'); c.setAttribute('aria-pressed','true'); }
      }
      if (materia) {
        var sel2 = '.card[data-href*="materia=' + encodeURIComponent(materia) + '"], .card[href*="materia=' + encodeURIComponent(materia) + '"]';
        var c2 = document.querySelector(sel2);
        if (c2) { c2.classList.add('active'); c2.setAttribute('aria-pressed','true'); }
      }
    } catch(e) {  }
  })();

  
  try {
    var currentPath = window.location.pathname.replace(/\/+$/, '') || '/';
    if (currentPath === '/' || currentPath === '/inicio') {
      carregarConteudo('/conteudo/inicio');
    }
  } catch (e) { console.warn('Erro ao decidir carregar conteúdo inicial:', e); }

  
  const sidebarEl = document.getElementById('sidebar');
  const toggleEl = document.getElementById('toggleBtn');
  const appShellEl = document.querySelector('.app-shell');
  if (toggleEl && sidebarEl && appShellEl) {
    toggleEl.addEventListener('click', function(e){
      e.preventDefault();
      const collapsed = sidebarEl.classList.toggle('collapsed');
      appShellEl.classList.toggle('sidebar-collapsed', collapsed);
      
      toggleEl.setAttribute('aria-expanded', String(!collapsed));
    });
  }

  
  const accountToggle = document.getElementById('accountToggle');
  const accountMenu = document.getElementById('accountMenu');
  if (accountToggle && accountMenu) {
    function openAccount(){
      accountToggle.setAttribute('aria-expanded','true');
      accountMenu.setAttribute('aria-hidden','false');
    }
    function closeAccount(){
      accountToggle.setAttribute('aria-expanded','false');
      accountMenu.setAttribute('aria-hidden','true');
    }
    accountToggle.addEventListener('click', function(e){ e.stopPropagation(); const open = accountMenu.getAttribute('aria-hidden') === 'true'; open ? openAccount() : closeAccount(); });
    accountToggle.addEventListener('keydown', function(e){ if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); accountToggle.click(); } if (e.key === 'Escape') closeAccount(); });
    
    window.addEventListener('click', function(e){ if (!accountToggle.contains(e.target)) closeAccount(); });
    window.addEventListener('keydown', function(e){ if (e.key === 'Escape') closeAccount(); });
  }

  
  
  window.addEventListener('click', function(e){
    try {
      
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.button === 1) return;
  var a = e.target.closest && e.target.closest('a.account-settings, a.side-settings');
      if (!a) return;
  var href = a.getAttribute('data-target') || a.getAttribute('href');
      if (!href) return;
      
      e.preventDefault();
      
      try { if (accountMenu) { accountMenu.setAttribute('aria-hidden','true'); if (accountToggle) accountToggle.setAttribute('aria-expanded','false'); } } catch(ex){}
      carregarConteudo(href);
    } catch(err) {  }
  }, true);

  
  window.addEventListener('pointerup', function(){
    document.querySelectorAll('.nav-item.pressing').forEach(function(n){ n.classList.remove('pressing'); });
  });

  
  const observer = new MutationObserver(function(mutations) {
    mutations.forEach(function(m) {
      m.addedNodes.forEach(function(node) {
        if (!(node instanceof HTMLElement)) return;
        node.querySelectorAll && node.querySelectorAll('.content-header').forEach(bindHeader);
      });
    });
  });
  observer.observe(mainContainer, { childList: true, subtree: true });

  function bindHeader(el) {
    if (el.dataset.bound) return;
    el.dataset.bound = '1';
    const article = el.closest('.content-item');
    const details = article && article.querySelector('.details');
    if (!details) return;
    function toggle() {
      const isHidden = details.hasAttribute('hidden');
      if (isHidden) {
        details.removeAttribute('hidden');
        el.setAttribute('aria-expanded', 'true');
        article.setAttribute('aria-open', 'true');
      } else {
        details.setAttribute('hidden', '');
        el.setAttribute('aria-expanded', 'false');
        article.removeAttribute('aria-open');
      }
    }
    el.addEventListener('click', function(e) { e.preventDefault(); toggle(); });
    el.addEventListener('keydown', function(e) { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); toggle(); } });
  }

  
  mainContainer.querySelectorAll && mainContainer.querySelectorAll('.content-header').forEach(bindHeader);
  

  
  mainContainer.addEventListener('submit', function(e){
    try {
      var form = e.target;
      if (!(form && form.tagName && form.tagName.toLowerCase() === 'form')) return;
      
      var action = form.getAttribute('action') || '';
      if (!(action.indexOf('/settings') === 0 || action.indexOf('/settings/') === 0 || action.indexOf('/admin/settings') === 0 || action.indexOf('/admin/settings/') === 0)) return;
      e.preventDefault();
      
      var fd = new FormData(form);
      
      var headers = { 'X-Requested-With': 'XMLHttpRequest' };
      
      var prev = form.querySelector('button[type=submit], button.btn');
      if (prev) { prev.disabled = true; prev.dataset._orig = prev.innerHTML; prev.innerHTML = 'Enviando...'; }
      fetch(action, { method: (form.method || 'POST').toUpperCase(), body: fd, headers: headers })
        .then(function(resp){
          if (!resp.ok) throw resp;
          
          var ct = resp.headers.get && resp.headers.get('content-type') || '';
          if (ct.indexOf('application/json') !== -1) return resp.json();
          return resp.text().then(function(t){ return { __html: t }; });
        })
        .then(function(data){
          try {
            
            if (data && data.ok && data.avatar_url) {
              var avatarUrl = data.avatar_url;
              try { var sep = avatarUrl.indexOf('?') !== -1 ? '&' : '?'; avatarUrl = avatarUrl + sep + 'v=' + Date.now(); } catch(e) {}
              try { updateAvatarDom(avatarUrl); } catch(e) { console.error('[avatar] erro ao chamar updateAvatarDom', e); }
            }
          } catch(e) { console.error('Erro ao processar resposta de avatar:', e); }

          
          try {
            if (data && data.ok) {
              try {
                var newName = (data.name) ? data.name : ((fd && typeof fd.get === 'function') ? (fd.get('name') || null) : null);
                if (newName) updateUserNameDom(newName);
                
                if (typeof data.sala !== 'undefined' && data.sala !== null) {
                  try {
                    try {
                      var label = data.admin_cargo ? ('Cargo: ' + data.admin_cargo) : ('Sala: ' + (data.sala || ''));
                    } catch (e) {
                      var label = 'Sala: ' + (data.sala || '');
                    }
                    document.querySelectorAll('.user-meta small').forEach(function(el){ try{ el.textContent = label; }catch(e){} });
                    document.querySelectorAll('.account-sala').forEach(function(el){ try{ el.textContent = label; }catch(e){} });
                    
                    var p = document.querySelector('#main-content .hero-inner p');
                    if (p) {
                      try {
                        
                        var txt = p.innerHTML || '';
                        txt = txt.replace(/sala\s*<strong>.*?<\/strong>/i, 'sala <strong>' + (data.sala || '') + '</strong>');
                        p.innerHTML = txt;
                      } catch(e) {}
                    }
                  } catch(e) {}
                }
              } catch(e) {}
            }
          } catch(e) { console.error('[user] erro ao aplicar nome retornado', e); }

          
          try {
            fetch('/api/avatar_status', { credentials: 'same-origin' })
              .then(function(r){ if (!r.ok) throw r; return r.json(); })
              .then(function(js){
                if (js && js.ok && js.avatar_url) {
                  try {
                    var aurl = js.avatar_url;
                    var sep2 = aurl.indexOf('?') !== -1 ? '&' : '?';
                    aurl = aurl + sep2 + 'v=' + Date.now();
                    updateAvatarDom(aurl);
                  } catch(e) { console.error('[avatar] erro ao aplicar avatar_url da API', e); }
                }
              }).catch(function(){  });
          } catch(e) {  }

          
          try {
            if (data && data.ok) {
              var settingsPath = (window.IS_ADMIN ? '/admin/settings' : '/conteudo/settings');
              carregarConteudo(settingsPath).then(function(){
                try { if (data && data.avatar_url) updateAvatarDom(data.avatar_url + (data.avatar_url.indexOf('?') !== -1 ? '&' : '?') + Date.now()); } catch(e) {}
              }).catch(function(){});
            }
          } catch(e) {}
        })
        .catch(function(err){
          
          if (err && typeof err.json === 'function') {
              err.json().then(function(j){
              alert((j.error) ? j.error : 'Erro ao processar requisição');
              var settingsPath = (window.IS_ADMIN ? '/admin/settings' : '/conteudo/settings');
              carregarConteudo(settingsPath);
            }).catch(function(){
              alert('Erro ao processar requisição');
            });
          } else {
            console.error('Erro no submit AJAX:', err);
            alert('Erro ao enviar formulário');
            var settingsPath = (window.IS_ADMIN ? '/admin/settings' : '/conteudo/settings');
            carregarConteudo(settingsPath);
          }
        })
        .finally(function(){ if (prev) { prev.disabled = false; prev.innerHTML = prev.dataset._orig || prev.innerHTML; } });
    } catch(ex) { console.error('Erro ao interceptar submit:', ex); }
  });

});


(function(){
  function sendLogout(){
    try{
      var url = '/api/logout';
      if (navigator && navigator.sendBeacon) {
        try { navigator.sendBeacon(url, new Blob([], {type: 'application/json'})); }
        catch(e){ try { navigator.sendBeacon(url, ''); } catch(e){} }
      } else {
        try { fetch(url, { method: 'POST', credentials: 'same-origin', keepalive: true }); } catch(e){}
      }
    }catch(e){}
  }
  window.addEventListener('beforeunload', sendLogout, {capture: true});
  window.addEventListener('unload', sendLogout, {capture: true});
})();
