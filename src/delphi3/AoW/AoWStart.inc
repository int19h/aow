{ The start-up checks of AoW.dpr, in the original's address order. AoW.dpr and the match host
  matchtest.dpr both include this file; the host needs Windows, Dialogs, AoWE and AoWReg. }

function CheckSystemMemory: Boolean;
var
  Status: TMemoryStatus;
begin
  Status.dwLength := SizeOf(Status);
  GlobalMemoryStatus(Status);
  if (Status.dwAvailVirtual shr 20) + (Status.dwAvailPhys shr 20) < 50 then
  begin
    ShowMessage(TranslateRStr(LowSytemResourcesRStr));
    Result := False;
  end
  else
    Result := True;
end;

function CanStartGame: Boolean;
begin
  Result := AoWEngine.FDemo or (GuaranteeAoWCD(
    TranslateRStr(PleaseInsertTheAoWCDRStr), TranslateRStr(PleaseInsertTheAoWCDRetryRStr)) <> #0);
end;
