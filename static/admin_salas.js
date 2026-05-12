(function(){
  function createModal() {
    var existing = document.getElementById('salas-modal');
    if (existing) return existing;
    var overlay = document.createElement('div');
    overlay.id = 'salas-modal';
    overlay.style.position = 'fixed';
    overlay.style.left = 0;
    overlay.style.top = 0;
    overlay.style.right = 0;
    overlay.style.bottom = 0;
    overlay.style.background = 'rgba(0,0,0,0.45)';
    overlay.style.display = 'flex';
    overlay.style.alignItems = 'center';
    overlay.style.justifyContent = 'center';
    overlay.style.zIndex = 9999;
    document.body.appendChild(overlay);
    overlay.addEventListener('click', function(ev){
      if (ev.target === overlay) overlay.remove();
    });
    return overlay;
  }

  function createAccountsModal(salaName, users){
    var existing = document.getElementById('salas-accounts-modal');
    if(existing) existing.remove();
    var overlay = document.createElement('div');
    overlay.id = 'salas-accounts-modal';
    overlay.style.position = 'fixed';
    overlay.style.left = 0;
    overlay.style.top = 0;
    overlay.style.right = 0;
    overlay.style.bottom = 0;
    overlay.style.background = 'rgba(0,0,0,0.45)';
    overlay.style.display = 'flex';
    overlay.style.alignItems = 'center';
    overlay.style.justifyContent = 'center';
    overlay.style.zIndex = 10001;
    var box = document.createElement('div');
    box.style.minWidth = '320px';
    box.style.maxWidth = '760px';
    box.style.background = '#fff';
    box.style.borderRadius = '8px';
    box.style.boxShadow = '0 6px 20px rgba(0,0,0,.12)';
    box.style.padding = '14px';
    box.style.maxHeight = '80vh';
    box.style.overflow = 'auto';
    var header = document.createElement('div'); header.style.display='flex'; header.style.justifyContent='space-between'; header.style.alignItems='center';
    var h = document.createElement('h3'); h.style.margin='0'; h.textContent = 'Contas — ' + (salaName || '');
    var close = document.createElement('button'); close.textContent = 'Fechar'; close.style.background='#eee'; close.style.border='none'; close.style.padding='6px 10px'; close.style.borderRadius='6px'; close.style.cursor='pointer';
    header.appendChild(h); header.appendChild(close);
    box.appendChild(header);
    var body = document.createElement('div'); body.style.marginTop='10px';
    if(!users || users.length === 0){
      var p = document.createElement('p'); p.textContent = 'Nenhuma conta encontrada para esta sala.'; body.appendChild(p);
    } else {
      var ul = document.createElement('ul'); ul.style.listStyle='none'; ul.style.padding='0'; ul.style.margin='0';
      users.forEach(function(u){
        var li = document.createElement('li'); li.style.padding='8px 0'; li.style.borderBottom='1px solid #f0f0f0'; li.dataset.uid = u.id;
        var left = document.createElement('div'); left.style.display='flex'; left.style.alignItems='center'; left.style.gap='10px';
        var em = document.createElement('div'); em.textContent = u.email || '(sem email)'; em.style.fontWeight='600';
        var nm = document.createElement('div'); nm.textContent = u.name || ''; nm.style.color='#666'; nm.style.fontSize='12px';
        left.appendChild(em); left.appendChild(nm);
        var actions = document.createElement('div'); actions.style.marginLeft = 'auto';
        var del = document.createElement('button'); del.textContent = 'Excluir'; del.style.background = '#fff'; del.style.border = '1px solid #ddd'; del.style.padding = '6px 8px'; del.style.borderRadius='6px'; del.style.cursor='pointer';
        actions.appendChild(del);
        li.appendChild(left);
        li.appendChild(actions);
        
        del.addEventListener('click', function(ev){
          ev.preventDefault();
          createConfirmModal('Confirma exclusão da conta "' + (u.email || u.name || u.id) + '"?', function(){
            fetch('/admin/users', {method: 'DELETE', credentials: 'same-origin', headers: {'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'}, body: JSON.stringify({id: u.id})})
              .then(function(r){ return r.json(); })
              .then(function(j){
                if(j.ok){ li.remove(); }
                else { alert(j.error || 'Erro ao deletar conta'); }
              }).catch(function(e){ alert('Erro: ' + e); });
          }, function(){  });
        });
        ul.appendChild(li);
      });
      body.appendChild(ul);
    }
    box.appendChild(body);
    overlay.appendChild(box);
    document.body.appendChild(overlay);
    function remove(){ overlay.remove(); }
    close.addEventListener('click', remove);
    overlay.addEventListener('click', function(ev){ if(ev.target === overlay) remove(); });
    return overlay;
  }

  function createConfirmModal(message, onConfirm, onCancel){
    var existing = document.getElementById('confirm-modal');
    if(existing) existing.remove();
    var overlay = document.createElement('div');
    overlay.id = 'confirm-modal';
    overlay.style.position = 'fixed';
    overlay.style.left = 0; overlay.style.top = 0; overlay.style.right = 0; overlay.style.bottom = 0;
    overlay.style.background = 'rgba(0,0,0,0.45)'; overlay.style.display = 'flex'; overlay.style.alignItems = 'center'; overlay.style.justifyContent = 'center'; overlay.style.zIndex = 11000;
    var box = document.createElement('div');
    box.style.minWidth = '320px'; box.style.maxWidth = '480px'; box.style.background = '#fff'; box.style.borderRadius = '8px'; box.style.boxShadow = '0 6px 20px rgba(0,0,0,.12)'; box.style.padding = '14px';
    var p = document.createElement('p'); p.style.margin='0 0 12px 0'; p.textContent = message || 'Confirma?';
    var actions = document.createElement('div'); actions.style.display='flex'; actions.style.justifyContent='flex-end'; actions.style.gap='8px';
    var btnCancel = document.createElement('button'); btnCancel.textContent = 'Cancelar'; btnCancel.style.background='#fff'; btnCancel.style.border='1px solid #ddd'; btnCancel.style.padding='6px 10px'; btnCancel.style.borderRadius='6px'; btnCancel.style.cursor='pointer';
    var btnOk = document.createElement('button'); btnOk.textContent = 'Excluir'; btnOk.style.background='#d9534f'; btnOk.style.color='#fff'; btnOk.style.border='none'; btnOk.style.padding='6px 10px'; btnOk.style.borderRadius='6px'; btnOk.style.cursor='pointer';
    actions.appendChild(btnCancel); actions.appendChild(btnOk);
    box.appendChild(p); box.appendChild(actions); overlay.appendChild(box); document.body.appendChild(overlay);
    function remove(){ overlay.remove(); }
    btnCancel.addEventListener('click', function(){ if(typeof onCancel === 'function') onCancel(); remove(); });
    btnOk.addEventListener('click', function(){ if(typeof onConfirm === 'function') onConfirm(); remove(); });
    overlay.addEventListener('click', function(ev){ if(ev.target === overlay){ if(typeof onCancel === 'function') onCancel(); remove(); } });
    return overlay;
  }

  function refreshHandlers(modal){
    var form = modal.querySelector('#add-sala-form');
    var list = modal.querySelector('#salas-list');
    var messages = modal.querySelector('#salas-messages');

    function showMsg(m){ if(messages) messages.textContent = m; setTimeout(function(){ if(messages) messages.textContent=''; },3000); }

    if(form){
      form.addEventListener('submit', function(ev){
        ev.preventDefault();
        var name = (form.querySelector('[name="name"]').value||'').trim();
        if(!name) return showMsg('Nome da sala é obrigatório');
        fetch('/admin/salas', {method:'POST', body: new URLSearchParams({name: name}), headers:{'X-Requested-With':'XMLHttpRequest'}})
          .then(r=>r.json()).then(function(j){
            if(j.ok){
              var li = document.createElement('li'); li.dataset.name = name; li.style.padding='6px 0'; li.style.borderBottom='1px solid #f0f0f0'; li.style.display='flex'; li.style.justifyContent='space-between';
              li.innerHTML = '<span>'+name+'</span> <div style="display:flex;gap:8px;align-items:center;"><button class="btn ghost small view-accounts" data-name="'+name+'">Contas</button> <button class="btn ghost small delete-sala" data-name="'+name+'">Excluir</button></div>';
              if(list) list.appendChild(li);
              
              try{ attachDeleteButtons(); }catch(e){}
              try{ attachViewButtons(); }catch(e){}
              form.reset();
            } else {
              showMsg(j.error || 'Erro ao criar');
            }
          }).catch(function(e){ showMsg('Erro: '+e); });
      });
    }

    function attachDeleteButtons(){
      var dels = modal.querySelectorAll('.delete-sala');
      dels.forEach(function(b){
        if(b.dataset._bound) return; b.dataset._bound = '1';
        b.addEventListener('click', function(ev){
          ev.preventDefault();
          var name = b.dataset.name;
          
          createConfirmModal('Confirma exclusão da sala "'+name+'"?', function(){
            
            createConfirmModal('Atenção: todas as contas associadas à sala "'+name+'" também serão excluídas. Deseja prosseguir?', function(){
              fetch('/admin/salas', {method:'DELETE', headers:{'Content-Type':'application/json','X-Requested-With':'XMLHttpRequest'}, body: JSON.stringify({name: name, force: true})})
                .then(r=>r.json()).then(function(j){
                  if(j.ok){
                    var li = b.closest('li'); if(li) li.remove();
                  } else {
                    var msg = j.error || 'Erro ao deletar';
                    if(j.users_deleted !== undefined){ msg += ' (contas apagadas: ' + j.users_deleted + ')'; }
                    showMsg(msg);
                  }
                }).catch(function(e){ showMsg('Erro: '+e); });
            }, function(){  });
          }, function(){  });
        });
      });
    }

    function attachViewButtons(){
      var views = modal.querySelectorAll('.view-accounts');
      views.forEach(function(b){
        if(b.dataset._bound_view) return; b.dataset._bound_view = '1';
        b.addEventListener('click', function(ev){
          ev.preventDefault();
          var name = b.dataset.name;
          fetch('/admin/salas/accounts?sala=' + encodeURIComponent(name), {credentials: 'same-origin'})
            .then(function(r){ return r.json(); })
            .then(function(j){
              if(!j.ok){
                var m = modal.querySelector('#salas-messages'); if(m) m.textContent = j.error || 'Erro ao buscar contas'; setTimeout(function(){ if(m) m.textContent=''; },3000); return;
              }
              var users = j.users || [];
              createAccountsModal(name, users);
            }).catch(function(e){
              var m = modal.querySelector('#salas-messages'); if(m) m.textContent = 'Erro: '+e; setTimeout(function(){ if(m) m.textContent=''; },3000);
            });
        });
      });
    }

    attachDeleteButtons();
    attachViewButtons();
  }

  document.addEventListener('click', function(ev){
    var btn = ev.target.closest && ev.target.closest('.side-salas');
    if(!btn) return;
    ev.preventDefault();
    var target = btn.dataset.target || '/admin/salas_ui';
    fetch(target).then(function(r){ return r.text(); }).then(function(html){
      var overlay = createModal();
      overlay.innerHTML = ''; 
      var wrapper = document.createElement('div');
      wrapper.innerHTML = html;
      overlay.appendChild(wrapper);
      var closeBtn = overlay.querySelector('#salas-close-btn');
      if(closeBtn) closeBtn.addEventListener('click', function(){ overlay.remove(); });
      refreshHandlers(wrapper);
    }).catch(function(e){ alert('Erro ao carregar salas: '+e); });
  });
})();
