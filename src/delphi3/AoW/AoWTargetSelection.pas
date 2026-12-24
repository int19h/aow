unit AoWTargetSelection;

{ AoWTargetSelection handlers recovered from AoW.exe.
  Class layouts and field offsets follow the original executable. }

interface

uses
  Forms, IvMulti, AoWArnoLine, AoWButton, AoWFrame, AoWImage, AoWLabel, AoWMemo, AoWPanel, AoWWindow, AoWE, Classes;

type
  TTargetSelectionDlg = class;


  { TTargetSelectionDlg (instance size 132, VMT 004445D8) }
  TTargetSelectionDlg = class(TDataModule)
  public
    published
    Dlg: TAOWWindow; { +0044 }
    CeltFrame: TAoWFrame; { +0048 }
    Close: TAOWButton; { +004C }
    Title: TAOWLabel; { +0050 }
    SIcon: TAOWImage; { +0054 }
    MainBtn: TAOWButton; { +0058 }
    DefaultMemo: TAOWMemo; { +005C }
    DefaultPnl: TAOWPanel; { +0060 }
    HeaderLbl: TAOWLabel; { +0064 }
    HeaderPnl: TAOWPanel; { +0068 }
    BorderImage: TAoWArnoLine; { +006C }
    SpellPnl: TAOWPanel; { +0070 }
    SpellMemo: TAOWMemo; { +0074 }
    TargetRangeLabel: TAOWLabel; { +0078 }
    TargetLbl: TAOWLabel; { +007C }
    Translator: TIvTranslator; { +0080 }
    public
    published procedure CloseClick; public
    published procedure MainBtnClick; public
  end;

var TargetSelectionDlg: TTargetSelectionDlg;

procedure ShowTargetSelection(Dialog: TTargetSelectionDlg; Control: TTargetSelectionControl; Change: TTargetSelectionChange);

implementation

uses AOWWinManager, SysUtils, AOWMWindow, AoWSWindow, AoWWinMan, AoWInfoWin;



procedure ShowTargetSelection(Dialog: TTargetSelectionDlg; Control: TTargetSelectionControl; Change: TTargetSelectionChange);
var P: Pointer; W: TAOWWindow;
begin
  with Dialog do
    case Change of tscActivated:
    begin
      repeat Dialog := Dialog until True;
      HeaderLbl.Text := Control.FTitle;
      MainBtn.Text := Control.FCancelText;
      DefaultMemo.Items.Assign(Control.FText);
      Dlg.Visible := True;
      if tmValidateDistance in Control.FTargetMode then TargetLbl.Text := IntToStr(Control.FRange) else TargetLbl.Text := LowerCase(TranslateRStr(UnlimitedRStr));
      BorderImage.ImageTop := Control.FSourceImage;
      BorderImage.ImageMiddle := Control.FValidTargetImage;
      BorderImage.ImageBottom := Control.FInvalidTargetImage;
      General.Manager.OverlayPriority := 49;
      W := MWindow.MapWindow;
      W.FModal := True;
      P := @MWindow;
      repeat Control := Control; P := P until True;
      TAOWWindow(Integer(W) + 0).Priority := 500;
      repeat W := W; Control := Control until True;
      SWindow.ScannerWindow.Priority := Dlg.Priority;
    end
    ; tscDeactivated:
    begin
      Dlg.Visible := False;
      MWindow.MapWindow.Priority := 0;
      MWindow.MapWindow.FModal := False;
      SWindow.ScannerWindow.Priority := 10;
      General.Manager.OverlayPriority := 0;
    end;
    end;
end;
procedure TTargetSelectionDlg.CloseClick;
begin
  General.PlayButtonSound(0);
  AoWHSMap.FTargetSelection.Deactivate;
end;

procedure TTargetSelectionDlg.MainBtnClick;
begin CloseClick; end;

end.
