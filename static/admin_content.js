
document.addEventListener('DOMContentLoaded', function() {
  document.querySelectorAll('form[action$="/delete"]').forEach(function(f){
    f.addEventListener('submit', function(e){
      if (!confirm('Deseja realmente deletar este conteúdo?')) {
        e.preventDefault();
      }
    });
  });

  
});
