unit AoWVideoDlg;

{ Draft declarations of AoWVideoDlg, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  PageTurnCtrl, AoWBookWindow, AoWSWindow, Classes, Forms, GFXE, IvMulti, AoWButton, AoWCheckBox, AoWFrame, AoWImage, AoWLabel, AoWListBox, AoWPanel, AoWVScroll, AoWWindow;

type
  TVideoDialog = class; TScreenMode = (scmWindowed, scmGame, scmTitle); { 0040B034 }


  { TVideoDialog: size $A4; $90 full screen, $91 change flag, $9C/$A0 display size. VMT 0040ADD4. }
  TVideoDialog = class(TDataModule)
  public
    published
    Dlg: TAOWWindow; { +0044 }
    CloseBut: TAOWButton; { +0048 }
    BCeltL: TAoWFrame; { +004C }
    Title: TAOWLabel; { +0050 }
    Close: TAOWButton; { +0054 }
    TCeltLR: TAOWImage; { +0058 }
    TopLine: TAoWFrame; { +005C }
    VideoLbl: TAOWLabel; { +0060 }
    TCeltPattern: TAOWImage; { +0064 }
    TitleIcon: TAOWImage; { +0068 }
    TCeltLL: TAOWImage; { +006C }
    DisplayModesLB: TAOWListBox; { +0070 }
    ResCB: TAOWCheckBox; { +0074 }
    ResSwLbl: TAOWLabel; { +0078 }
    ApplyBtn: TAOWButton; { +007C }
    T3LBPnl: TAOWPanel; { +0080 }
    VideoSB: TAOWVScrollBar; { +0084 }
    Translator: TIvTranslator; { +0088 }
    public
    FDisplayModes: TDisplayModeList; { $8C }
    FFullScreen: TScreenMode; { $90; 0040B034 }
    { conflict: FFullScreen: Byte; }
    FModeChanged: Boolean; { $91; 0040B034 } FReserved92: Word; FSceneWidth, FSceneHeight: Integer; { $94/$98; 0040B06C }
    FDisplayWidth: Integer; { $9C; 0040B04C }
    { conflict: FWidth: Integer; }
    FDisplayHeight: Integer; { $A0; 0040B04C }
    { conflict: FHeight: Integer; }
    procedure SetSceneSize(W, H: Integer);
    procedure ApplyMode;
    procedure ShowModes;
    function CurrentMode: Integer;
    procedure ChangeResolution(W, H: Integer);
    procedure UpdateModes;
    published procedure CloseButClick; public  { draft }
    published procedure VideoDlgWindowCreate; public  { draft }
    published procedure VideoDlgWindowDestroy; public  { draft }
    published procedure ApplyBtnClick; public  { draft }
    published procedure ResCBChange(Sender: TObject); public
    published procedure DlgKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState); public
    published procedure DlgShow; public  { draft }
  end;

var
  VideoDialog: TVideoDialog;

procedure SetVideoMode(Dialog: TVideoDialog; FullScreen: TScreenMode);
{ conflict: procedure SetVideoMode(Dialog: TVideoDialog; FullScreen: Byte); }
procedure SetVideoSize(Dialog: TVideoDialog; Width, Height: Integer);

implementation

uses Windows, SysUtils, DisplayC, HSEngine, AoWE, AoWReg, AoWUnit, AoWWinMan, AOWMWindow;

procedure TVideoDialog.VideoDlgWindowCreate;
begin
  FDisplayModes := TDisplayModeList.Create;
  ListDisplayModes(FDisplayModes, 0, 0, 16);
end;

procedure TVideoDialog.VideoDlgWindowDestroy;
begin
  FDisplayModes.Free;
end;

procedure SetVideoMode(Dialog: TVideoDialog; FullScreen: TScreenMode);
{ conflict: procedure SetVideoMode(Dialog: TVideoDialog; FullScreen: Byte); }
begin
  if FullScreen <> Dialog.FFullScreen then
  begin
    Dialog.FFullScreen := FullScreen;
    Dialog.FModeChanged := True;
  end;
end;


procedure SetVideoSize(Dialog: TVideoDialog; Width, Height: Integer);
begin
  Dialog.FDisplayWidth := Width;
  Dialog.FDisplayHeight := Height;
  if Dialog.FFullScreen = scmGame then Dialog.FModeChanged := True;
end;

procedure TVideoDialog.SetSceneSize(W, H: Integer);
begin
  FSceneWidth := W; FSceneHeight := H;
  if FFullScreen = scmTitle then FModeChanged := True;
end;

procedure TVideoDialog.UpdateModes;
var
  I: Integer;
  Mode: TDisplayModeItem;
  S: string;
begin
  DisplayModesLB.Items.Clear;
  DisplayModesLB.Items.AddObject(TranslateRStr(DesktopWindowRStr), TObject(-1));
  for I := 0 to FDisplayModes.Count - 1 do
  begin
    Mode := FDisplayModes.Items[I];
    if (Mode.Width >= 640) and (Mode.Height >= 480) then
      DisplayModesLB.Items.AddObject(TranslateRStr(FullScreenRStr) + ':' + IntToStr(Mode.Width) + 'x' + IntToStr(Mode.Height), TObject(I));
  end;
  DisplayModesLB.Selected := CurrentMode;
  if DisplayModesLB.Selected <> -1 then
  begin
    S := DisplayModesLB.Items[DisplayModesLB.Selected];
    S := S + ' (' + LowerCase(TranslateRStr(CurrentRStr)) + ')';
    DisplayModesLB.Items[DisplayModesLB.Selected] := S;
  end;
end;

procedure TVideoDialog.ShowModes;
begin
  Dlg.Visible := True;
  UpdateModes;
end;


procedure TVideoDialog.ChangeResolution(W, H: Integer);
begin
  if W <> 0 then
  begin
    if AoWUnit.MainForm.DXDC = AoWUnit.MainForm.Display.ActiveDC then
    begin
      if (W <> AoWUnit.MainForm.DXDC.DisplayWidth) or (H <> AoWUnit.MainForm.DXDC.DisplayHeight) then
      begin
        AoWUnit.MainForm.DXDC.SwitchResolution(W, H); MWindow.MapViewer.ResetStaticSurface;
        if Dlg.Visible then begin Dlg.FBackSurface.Free; Dlg.FBackSurface := nil; end;
      end;
    end
    else
    begin
      AoWUnit.MainForm.DXDC.DisplayWidth := W; AoWUnit.MainForm.DXDC.DisplayHeight := H;
      AoWUnit.MainForm.Display.SwapDC;
    end;
  end
  else if AoWUnit.MainForm.Display.ActiveDC = AoWUnit.MainForm.DXDC then AoWUnit.MainForm.Display.SwapDC;
  UpdateModes; General.ResetLayout;
end;

procedure TVideoDialog.ApplyMode;
begin
  if FModeChanged then
  begin
    if AoWUnit.MainForm.Display.ActiveDC <> nil then
      case FFullScreen of
        scmGame: if AoWUnit.MainForm.Display.ActiveDC <> AoWUnit.MainForm.WinDC then ChangeResolution(FDisplayWidth, FDisplayHeight)
           else ChangeResolution(0, 0);
        scmTitle: if AoWUnit.MainForm.Display.ActiveDC <> AoWUnit.MainForm.WinDC then
             if AoWEngine.FRegistry.GetAllowResolutionSwitches and (AoWUnit.MainForm.Display.ActiveDC <> AoWUnit.MainForm.WinDC) then
               ChangeResolution(FSceneWidth, FSceneHeight)
             else ChangeResolution(FDisplayWidth, FDisplayHeight)
           else ChangeResolution(0, 0);
        scmWindowed: ChangeResolution(0, 0);
      end
    else
      case FFullScreen of
        scmTitle: if AoWEngine.FRegistry.GetAllowResolutionSwitches then
           begin
             AoWUnit.MainForm.DXDC.DisplayWidth := FSceneWidth;
             AoWUnit.MainForm.DXDC.DisplayHeight := FSceneHeight;
             AoWUnit.MainForm.Display.BackSurfaceWidth := AoWUnit.MainForm.DXDC.DisplayWidth;
             AoWUnit.MainForm.Display.BackSurfaceHeight := AoWUnit.MainForm.DXDC.DisplayHeight;
           end;
        scmGame: begin
             AoWUnit.MainForm.DXDC.DisplayWidth := FDisplayWidth;
             AoWUnit.MainForm.DXDC.DisplayHeight := FDisplayHeight;
             AoWUnit.MainForm.Display.BackSurfaceWidth := AoWUnit.MainForm.DXDC.DisplayWidth;
             AoWUnit.MainForm.Display.BackSurfaceHeight := AoWUnit.MainForm.DXDC.DisplayHeight;
           end;
      end;
    FModeChanged := False;
  end;
end;

procedure TVideoDialog.CloseButClick;
begin
  General.PlayButtonSound(0);
  Dlg.Visible := False;
end;

function TVideoDialog.CurrentMode: Integer;
var
  W, H, I: Integer;
begin
  if AoWUnit.MainForm.DXDC = AoWUnit.MainForm.Display.ActiveDC then
  begin
    W := AoWUnit.MainForm.DXDC.DisplayWidth; H := AoWUnit.MainForm.DXDC.DisplayHeight;
    I := FDisplayModes.Count - 1;
    while (I >= 0) and ((W <> FDisplayModes.Items[I].Width) or (H <> FDisplayModes.Items[I].Height)) do Dec(I);
    Result := DisplayModesLB.Items.IndexOfObject(TObject(I));
  end
  else Result := 0;
end;

procedure TVideoDialog.ApplyBtnClick;
var
  I: Integer;
begin
  General.PlayButtonSound(0);
  if DisplayModesLB.Selected <> -1 then
  begin
    I := Integer(DisplayModesLB.Items.Objects[DisplayModesLB.Selected]);
    if I <> -1 then
    begin
      FDisplayWidth := FDisplayModes.Items[I].Width;
      FDisplayHeight := FDisplayModes.Items[I].Height;
      ChangeResolution(FDisplayWidth, FDisplayHeight); FFullScreen := scmGame;
    end
    else
    begin
      FFullScreen := scmWindowed; ChangeResolution(0, 0);
    end;
  end;
end;

procedure TVideoDialog.ResCBChange(Sender: TObject);
begin
  if TAOWCheckBox(Sender).Checked then General.PlayButtonSound(1) else General.PlayButtonSound(2);
  AoWEngine.FRegistry.SetAllowResolutionSwitches(ResCB.Checked);
end;

procedure TVideoDialog.DlgKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState);
begin
  General.Manager.FAligned := False;
  if Key = VK_ESCAPE then Dlg.Visible := False;
end;

procedure TVideoDialog.DlgShow;
begin
  VideoDialog.ResCB.Checked := AoWEngine.FRegistry.GetAllowResolutionSwitches;
end;

end.
