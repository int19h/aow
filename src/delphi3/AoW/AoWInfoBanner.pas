unit AoWInfoBanner;

{ Draft declarations of AoWInfoBanner, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  AOWControlWin, Classes, Controls, Forms, AOWMenu, AoWLabel, AoWMemo, AoWVScroll;

type
  TInfoBanner = class;


  { TInfoBanner (instance size 84, VMT 00406F44) }
  TInfoBanner = class(TDataModule)
  public
    published
    HeaderLbl: TAOWLabel; { +0044 }
    InfoMemo: TAOWMemo; { +0048 }
    BannerPopup: TAOWMenu; { +004C }
    InfoMemoSB: TAOWVScrollBar; { +0050 }
    public
    procedure ShowInfo(const Header: string; Description: TStrings); { 0040701C }
    published procedure BannerPopupMouseDown(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer); public
  end;


var
  InfoBanner: TInfoBanner;

implementation
uses AoWItemBanner;
procedure TInfoBanner.ShowInfo(const Header: string; Description: TStrings);
begin
  HeaderLbl.Text := Header;
  InfoMemo.Items.Text := Description.Text;
end;

procedure TInfoBanner.BannerPopupMouseDown(Sender: TObject; Button: TMouseButton; Shift: TShiftState; X, Y: Integer);
begin
  if Button = mbRight then BannerPopup.Visible := False;
end;


end.
