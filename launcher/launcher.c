/* GameSubOverlay.exe: starts runtime\pythonw.exe -m gamesub_overlay <arguments> from the
   folder this exe is in, without a console window. Built by launcher/CMakeLists.txt. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdio.h>
#include <wchar.h>

static const wchar_t TITLE[] = L"GameSub Overlay";

static int fail(const wchar_t *what, const wchar_t *path, DWORD error)
{
    wchar_t text[2048];
    swprintf(text, 2048, L"%ls\n\n%ls\n\n(error %lu) Extract the whole ZIP file again into a folder you can write to.",
             what, path, (unsigned long)error);
    MessageBoxW(NULL, text, TITLE, MB_ICONERROR | MB_OK);
    return 1;
}

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR args, int show)
{
    (void)instance; (void)previous; (void)show;
    wchar_t dir[32768];
    DWORD n = GetModuleFileNameW(NULL, dir, 32768);
    if (n == 0 || n >= 32768)
        return fail(L"Cannot find where GameSubOverlay.exe is.", L"", GetLastError());
    wchar_t *slash = wcsrchr(dir, L'\\');
    if (slash) *slash = 0;

    wchar_t exe[33000];
    swprintf(exe, 33000, L"%ls\\runtime\\pythonw.exe", dir);
    if (GetFileAttributesW(exe) == INVALID_FILE_ATTRIBUTES)
        return fail(L"The bundled Python runtime is missing:", exe, GetLastError());

    size_t size = wcslen(exe) + wcslen(args) + 64;
    wchar_t *command = (wchar_t *)HeapAlloc(GetProcessHeap(), 0, size * sizeof(wchar_t));
    if (!command) return 1;
    swprintf(command, size, L"\"%ls\" -m gamesub_overlay %ls", exe, args);

    STARTUPINFOW si;
    PROCESS_INFORMATION pi;
    ZeroMemory(&si, sizeof si);
    si.cb = sizeof si;
    if (!CreateProcessW(exe, command, NULL, NULL, FALSE, 0, NULL, dir, &si, &pi))
        return fail(L"Could not start the bundled Python runtime:", exe, GetLastError());
    AllowSetForegroundWindow(pi.dwProcessId);   /* so its first-run dialogs come to the front */
    CloseHandle(pi.hThread);
    CloseHandle(pi.hProcess);
    return 0;
}
