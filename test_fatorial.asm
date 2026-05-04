section .data
  format_out: db "%d", 10, 0
  format_in:  db "%d", 0
  scan_int:   dd 0

section .text
  extern printf
  extern scanf
  global _start

_start:
  push ebp
  mov  ebp, esp

  ; --- início do código gerado ---
  sub esp, 4
  sub esp, 4
  sub esp, 4
  mov eax, 1
  mov [ebp-12], eax
  push dword scan_int
  push dword format_in
  call scanf
  add esp, 8
  mov eax, [scan_int]
  mov [ebp-8], eax
  mov eax, 2
  mov [ebp-4], eax
loop_31:
  mov eax, [ebp-4]
  push eax
  mov eax, [ebp-8]
  push eax
  mov eax, 1
  pop ecx
  add eax, ecx
  pop ecx
  cmp ecx, eax
  mov eax, 0
  mov ecx, 1
  cmovl eax, ecx
  cmp eax, 0
  je exit_31
  mov eax, [ebp-12]
  push eax
  mov eax, [ebp-4]
  pop ecx
  imul ecx
  mov [ebp-12], eax
  mov eax, [ebp-4]
  push eax
  mov eax, 1
  pop ecx
  add eax, ecx
  mov [ebp-4], eax
  jmp loop_31
exit_31:
  mov eax, [ebp-12]
  push eax
  push format_out
  call printf
  add esp, 8
  ; --- fim do código gerado ---

  mov esp, ebp
  pop ebp
  mov eax, 1
  xor ebx, ebx
  int 0x80
