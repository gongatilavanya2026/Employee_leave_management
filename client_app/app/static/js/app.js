$(function () {
  const csrfToken = $('meta[name="csrf-token"]').attr('content');
  $.ajaxSetup({ headers: { 'X-CSRFToken': csrfToken } });

  function feedback(target, message, kind = 'danger') {
    $(target).removeClass('text-danger text-success').text(message).addClass(kind === 'success' ? 'text-success' : 'text-danger');
  }

  function refreshList() {
    const params = new URLSearchParams(window.location.search);
    params.set('partial', '1');
    $('#leave-list').addClass('is-loading').load(`/leaves?${params.toString()}`, function () {
      $('#leave-list').removeClass('is-loading');
    });
  }

  function handleUnauthorized(xhr) {
    if (xhr.status === 401 && xhr.responseJSON?.login_required) {
      window.location.href = '/login';
      return true;
    }
    return false;
  }

  $('#leave-form').on('submit', function (event) {
    event.preventDefault();
    const form = this;
    const button = $(form).find('button[type="submit"]');
    const data = Object.fromEntries(new FormData(form).entries());
    if (data.end_date < data.start_date) {
      feedback('#feedback', 'End date must be on or after start date.');
      return;
    }
    button.prop('disabled', true).html('<span class="spinner-border spinner-border-sm me-2"></span>Submitting…');
    feedback('#feedback', '');
    $.ajax({ url: '/api/leaves', method: 'POST', contentType: 'application/json', data: JSON.stringify(data) })
      .done((result) => {
        feedback('#feedback', result.message || 'Leave request submitted successfully.', 'success');
        form.reset();
        refreshList();
      })
      .fail((xhr) => {
        if (!handleUnauthorized(xhr)) feedback('#feedback', xhr.responseJSON?.error || 'Unable to submit the request.');
      })
      .always(() => button.prop('disabled', false).html('<i class="bi bi-send me-2"></i>Submit request'));
  });

  $(document).on('click', '.edit-request', function () {
    const button = $(this);
    const form = $('#edit-leave-form')[0];
    form.elements.leave_id.value = button.data('id');
    form.elements.leave_type.value = button.data('type');
    form.elements.start_date.value = button.data('start');
    form.elements.end_date.value = button.data('end');
    form.elements.reason.value = button.data('reason');
    $('#editLeaveModal .modal-feedback').text('');
    bootstrap.Modal.getOrCreateInstance(document.getElementById('editLeaveModal')).show();
  });

  $('#edit-leave-form').on('submit', function (event) {
    event.preventDefault();
    const form = this;
    const id = form.elements.leave_id.value;
    const data = {
      leave_type: form.elements.leave_type.value,
      start_date: form.elements.start_date.value,
      end_date: form.elements.end_date.value,
      reason: form.elements.reason.value
    };
    if (data.end_date < data.start_date) {
      feedback('#editLeaveModal .modal-feedback', 'End date must be on or after start date.');
      return;
    }
    const button = $(form).find('button[type="submit"]');
    button.prop('disabled', true);
    $.ajax({ url: `/api/leaves/${id}`, method: 'PATCH', contentType: 'application/json', data: JSON.stringify(data) })
      .done((result) => {
        bootstrap.Modal.getOrCreateInstance(document.getElementById('editLeaveModal')).hide();
        refreshList();
        if ($('#feedback').length) feedback('#feedback', result.message, 'success');
      })
      .fail((xhr) => {
        if (!handleUnauthorized(xhr)) feedback('#editLeaveModal .modal-feedback', xhr.responseJSON?.error || 'Update failed.');
      })
      .always(() => button.prop('disabled', false));
  });

  $(document).on('click', '.cancel-request', function () {
    const id = $(this).data('id');
    if (!window.confirm('Cancel this pending leave request?')) return;
    const button = $(this).prop('disabled', true);
    $.ajax({ url: `/api/leaves/${id}`, method: 'DELETE' })
      .done((result) => { refreshList(); if ($('#feedback').length) feedback('#feedback', result.message, 'success'); })
      .fail((xhr) => { if (!handleUnauthorized(xhr)) window.alert(xhr.responseJSON?.error || 'Cancellation failed.'); })
      .always(() => button.prop('disabled', false));
  });

  $(document).on('click', '.decision-btn', function () {
    const button = $(this);
    const status = button.data('status');
    const form = $('#decision-form')[0];
    form.elements.leave_id.value = button.data('id');
    form.elements.status.value = status;
    form.elements.admin_comment.value = '';
    $('#decisionModal .decision-copy').text(`You are about to ${status.toLowerCase()} this leave request.`);
    $('#decisionModal .modal-feedback').text('');
    const confirmButton = $('#decision-form button[type="submit"]');
    confirmButton.toggleClass('btn-danger', status === 'Rejected').toggleClass('btn-primary', status === 'Approved').text(`Confirm ${status.toLowerCase()}`);
    bootstrap.Modal.getOrCreateInstance(document.getElementById('decisionModal')).show();
  });

  $('#decision-form').on('submit', function (event) {
    event.preventDefault();
    const form = this;
    const id = form.elements.leave_id.value;
    const data = { status: form.elements.status.value, admin_comment: form.elements.admin_comment.value };
    const button = $(form).find('button[type="submit"]');
    button.prop('disabled', true);
    $.ajax({ url: `/api/leaves/${id}/decision`, method: 'PATCH', contentType: 'application/json', data: JSON.stringify(data) })
      .done(() => { bootstrap.Modal.getOrCreateInstance(document.getElementById('decisionModal')).hide(); refreshList(); })
      .fail((xhr) => { if (!handleUnauthorized(xhr)) feedback('#decisionModal .modal-feedback', xhr.responseJSON?.error || 'Decision failed.'); })
      .always(() => button.prop('disabled', false));
  });
});
