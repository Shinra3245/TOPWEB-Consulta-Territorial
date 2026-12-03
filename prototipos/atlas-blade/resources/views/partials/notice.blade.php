@php
  $tone = $tone ?? 'info';
  $noticeClass = $tone === 'warning' ? 'notice notice-warning' : 'notice';
@endphp
<div class="{{ $noticeClass }}" role="note">
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    <circle cx="12" cy="12" r="10"/>
    <line x1="12" y1="16" x2="12" y2="12"/>
    <line x1="12" y1="8" x2="12.01" y2="8"/>
  </svg>
  <div>{!! $message !!}</div>
</div>
