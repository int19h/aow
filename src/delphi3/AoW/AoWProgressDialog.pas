unit AoWProgressDialog;

{ Draft declarations of AoWProgressDialog, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Stub bodies are placeholders for source recovery. }

interface

uses
  AoWCampaignSettings, Forms, IvMulti, AOWGauge, AoWFrame, AoWImage, AoWLabel, AoWWindow, Classes;

type
  TProgressDialog = class;


  { TProgressDialog (instance size 108, VMT 004131A0) }
  TProgressDialog = class(TDataModule)
  public
    published
    Title: TAOWLabel; { +0044 }
    TCeltLineL: TAOWImage; { +0048 }
    BCeltL: TAoWFrame; { +004C }
    StatusLbl: TAOWLabel; { +0050 }
    ProgDlg: TAOWWindow; { +0054 }
    Bar: TAoWGauge; { +0058 }
    TCeltL: TAoWFrame; { +005C }
    AOWImage1: TAOWImage; { +0060 }
    AOWImage2: TAOWImage; { +0064 }
    Translator: TIvTranslator; { +0068 }
    public
  end;


var
  ProgressDialog: TProgressDialog;

implementation uses AOWChatWin;


end.
