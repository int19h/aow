unit AoWRelations;

{ Partly recovered AoWRelations handlers, from AoW.exe.
  Layouts and VMT order follow data/classes.json; guessed signatures are marked draft.
  Any remaining stub bodies are placeholders for source recovery. }

interface

uses
  AoWArnoLine, Classes, Forms, Engine, GFXE, IvMulti, AoWE, EventLog, AoWComp, AoWButton, AoWCheckBox, AoWFrame, AoWHScroll, AoWImage, AoWLabel, AoWListBox, AoWMemo, AoWPanel, AoWVScroll, AoWWindow;

type
  TRelWindow = class;


  { TRelWindow (size $2A8, VMT 00423988): $280 diplomatic actions, $288 player indices, $28C race indices, $290 controls. }
  TRelWindow = class(TDataModule)
  public
    published
    RelWin: TAOWWindow; { +0044 }
    RShield: TAOWImage; { +0048 }
    LShield: TAOWImage; { +004C }
    MExitBtn: TAOWButton; { +0050 }
    RelPnl: TAOWPanel; { +0054 }
    RIncomingPnl: TAOWPanel; { +0058 }
    MAcceptBtn: TAOWButton; { +005C }
    MRejectBtn: TAOWButton; { +0060 }
    MScroll: TAOWVScrollBar; { +0064 }
    P1I: TAOWImage; { +0068 }
    P2I: TAOWImage; { +006C }
    P3I: TAOWImage; { +0070 }
    P4I: TAOWImage; { +0074 }
    P5I: TAOWImage; { +0078 }
    P6I: TAOWImage; { +007C }
    P7I: TAOWImage; { +0080 }
    P8I: TAOWImage; { +0084 }
    P9I: TAOWImage; { +0088 }
    P10I: TAOWImage; { +008C }
    P11I: TAOWImage; { +0090 }
    P12I: TAOWImage; { +0094 }
    R1I: TAOWImage; { +0098 }
    R2I: TAOWImage; { +009C }
    R3I: TAOWImage; { +00A0 }
    R4I: TAOWImage; { +00A4 }
    R5I: TAOWImage; { +00A8 }
    R6I: TAOWImage; { +00AC }
    R7I: TAOWImage; { +00B0 }
    R8I: TAOWImage; { +00B4 }
    R9I: TAOWImage; { +00B8 }
    R10I: TAOWImage; { +00BC }
    R11I: TAOWImage; { +00C0 }
    R12I: TAOWImage; { +00C4 }
    FaceShadow: TAOWImage; { +00C8 }
    MMemo: TAOWMemo; { +00CC }
    MBGoldLbl: TAOWLabel; { +00D0 }
    MIcon: TAOWImage; { +00D4 }
    RMsgEditPnl: TAOWPanel; { +00D8 }
    RSBribePnl: TAOWPanel; { +00DC }
    SScroll: TAOWVScrollBar; { +00E0 }
    SMemo: TAOWMemo; { +00E4 }
    SBGoldSlid: TAOWHScrollBar; { +00E8 }
    ActionPnl: TAOWPanel; { +00EC }
    LInfoPlayerPnl: TAOWPanel; { +00F0 }
    RNewActionPnl: TAOWPanel; { +00F4 }
    AExit: TAOWButton; { +00F8 }
    APlayer: TAOWLabel; { +00FC }
    LInfoRacePnl: TAOWPanel; { +0100 }
    ARace2: TAOWLabel; { +0104 }
    AAlignment: TAOWImage; { +0108 }
    AAlignmentLbl: TAOWLabel; { +010C }
    P1CB: TAOWCheckBox; { +0110 }
    P2CB: TAOWCheckBox; { +0114 }
    P3CB: TAOWCheckBox; { +0118 }
    P4CB: TAOWCheckBox; { +011C }
    P5CB: TAOWCheckBox; { +0120 }
    P6CB: TAOWCheckBox; { +0124 }
    P7CB: TAOWCheckBox; { +0128 }
    P8CB: TAOWCheckBox; { +012C }
    P9CB: TAOWCheckBox; { +0130 }
    P10CB: TAOWCheckBox; { +0134 }
    P11CB: TAOWCheckBox; { +0138 }
    P12CB: TAOWCheckBox; { +013C }
    FaceFr: TAOWImage; { +0140 }
    R1CB: TAOWCheckBox; { +0144 }
    R2CB: TAOWCheckBox; { +0148 }
    R3CB: TAOWCheckBox; { +014C }
    R4CB: TAOWCheckBox; { +0150 }
    R5CB: TAOWCheckBox; { +0154 }
    R6CB: TAOWCheckBox; { +0158 }
    R7CB: TAOWCheckBox; { +015C }
    R8CB: TAOWCheckBox; { +0160 }
    R9CB: TAOWCheckBox; { +0164 }
    R10CB: TAOWCheckBox; { +0168 }
    R11CB: TAOWCheckBox; { +016C }
    R12CB: TAOWCheckBox; { +0170 }
    PlyrGlow: TAOWImage; { +0174 }
    NoContact: TAOWLabel; { +0178 }
    ASelect: TAOWButton; { +017C }
    ActionsLB: TAOWListBox; { +0180 }
    ActionSB: TAOWVScrollBar; { +0184 }
    LBActionsPnl: TAOWPanel; { +0188 }
    ActionLbl: TAOWLabel; { +018C }
    PIRelIcn: TAOWImage; { +0190 }
    PIRelLbl: TAOWLabel; { +0194 }
    PIRelPnl: TAOWPanel; { +0198 }
    PIRelV: TAOWLabel; { +019C }
    APlyrIcon: TAOWImage; { +01A0 }
    APlyrType: TAOWLabel; { +01A4 }
    PlStatIcn: TAOWImage; { +01A8 }
    PlStatLbl: TAOWLabel; { +01AC }
    PIStatPnl: TAOWPanel; { +01B0 }
    PlStatV: TAOWLabel; { +01B4 }
    PTypePnl: TAOWPanel; { +01B8 }
    PIFrame: TAOWPanel; { +01BC }
    RIFrame: TAOWPanel; { +01C0 }
    RIRelPnl: TAOWPanel; { +01C4 }
    RAlignPnl: TAOWPanel; { +01C8 }
    RlRelIcn: TAOWImage; { +01CC }
    RIRelLbl: TAOWLabel; { +01D0 }
    RlRelV: TAOWLabel; { +01D4 }
    MBGoldBribeV: TAOWLabel; { +01D8 }
    MBGoldIcn: TAOWImage; { +01DC }
    MBGoldPnl: TAOWPanel; { +01E0 }
    MBManaPnl: TAOWPanel; { +01E4 }
    MBManaLbl: TAOWLabel; { +01E8 }
    MBManaBribeV: TAOWLabel; { +01EC }
    MBManaIcn: TAOWImage; { +01F0 }
    MsgLbl: TAOWLabel; { +01F4 }
    MsgSendBtn: TAOWButton; { +01F8 }
    MsgCancelBtn: TAOWButton; { +01FC }
    RSBribe2: TAoWFrame; { +0200 }
    SBGoldV: TAOWLabel; { +0204 }
    SBGoldIcn: TAOWImage; { +0208 }
    SBGold: TAOWPanel; { +020C }
    SBMana: TAOWPanel; { +0210 }
    SBManaV: TAOWLabel; { +0214 }
    SBManaIcn: TAOWImage; { +0218 }
    RSBSep1: TAoWFrame; { +021C }
    SBribeBtn: TAOWLabel; { +0220 }
    SBManaSlid: TAOWHScrollBar; { +0224 }
    SBIcon: TAOWImage; { +0228 }
    RSBSendBtn: TAOWButton; { +022C }
    RBSCanlBtn: TAOWButton; { +0230 }
    StatusGlow: TAOWImage; { +0234 }
    BribeHeaderLbl: TAOWLabel; { +0238 }
    RMsgRecPnl: TAOWPanel; { +023C }
    RMMemo: TAOWMemo; { +0240 }
    RMHeaderLbl: TAOWLabel; { +0244 }
    RMReplyBtn: TAOWButton; { +0248 }
    RMCancelBtn: TAOWButton; { +024C }
    RMExitBtn: TAOWButton; { +0250 }
    IncommingInfoPnl: TAOWPanel; { +0254 }
    IIOkBtn: TAOWButton; { +0258 }
    IIExitBtn: TAOWButton; { +025C }
    IRScroll: TAOWVScrollBar; { +0260 }
    IIMemo: TAOWMemo; { +0264 }
    IIIcon: TAOWImage; { +0268 }
    Translator: TIvTranslator; { +026C }
    OfTheLbl: TAOWLabel; { +0270 }
    PRaceLbl: TAOWLabel; { +0274 }
    public
    FSelectedIndex: Integer; { $278 }
    FAction: TDiplomaticAction; { $27C }
    FActions: TDiplomaticActionList; { $280 }
    FInfoPlayer, FInfoRace: Shortint; { $284, $285 }
    FSelectedPlayer: Shortint; { $286 }
    FSelectedRace: Shortint; { $287 }
    FPlayers: TIntegerList; { $288 }
    FRaces: TIntegerList; { $28C }
    FControls: TList; { $290 }
    FDone: TExecuteDoneEvent; { $294 }
    FEvent: TDiplomaticActionEventLog; { $29C }
    FGlowIntensity: Integer; { $2A0 }
    FGlowIncreasing: Boolean; { $2A4 }
    F_RelWindow_2A5: array[0..2] of Byte;
    procedure FillPlayers;
    procedure ShowRelations(Player: Integer);
    procedure ResetChecks;
    procedure ShowPlayerActions(Player: Shortint);
    procedure ShowPlayerInformation(Player: Shortint);
    procedure HighlightPlayer(Player: Shortint);
    procedure ShowRaceInformation(Race: Byte);
    procedure HighlightRace(Race: Shortint);
    procedure SetAction(Action: TDiplomaticAction);
    procedure FinishEvent;
    procedure FinishDialog;
    procedure ClearActions;
    published procedure ExitClick; public  { draft }
    published procedure P1CBChange(Sender: TObject); public
    published procedure RelWindowCreate; public  { draft }
    published procedure RelWindowDestroy; public  { draft }
    published procedure P1CBPreDraw(Sender: TAoWComponent; Surface: TSurfaceDesc); public
    published procedure R1CBPreDraw(Sender: TObject; Surface: TSurfaceDesc); public
    published procedure R1CBChange(Sender: TObject); public
    published procedure P1IDraw(Sender: TObject; Surface: TSurfaceDesc); public
    published procedure R1IDraw(Sender: TAoWComponent; Surface: TSurfaceDesc); public
    published procedure MAcceptBtnClick; public  { draft }
    published procedure MRejectBtnClick; public  { draft }
    published procedure PlyrGlowUpdate; public  { draft }
    published procedure PlyrGlowDraw(Sender: TObject; Surface: TSurfaceDesc); public
    published procedure FaceFrPreDraw(Sender: TObject; Surface: TSurfaceDesc); public
    published procedure SBGoldSlidChange(Sender: TObject); public  { draft }
    published procedure RelWinHide; public  { draft }
    published procedure ASelectClick; public  { draft }
    published procedure ActionsLBChange(Sender: TObject); public  { draft }
    published procedure CancelSelectedAction; public  { draft }
    published procedure ChangeActionMessage(Sender: TAOWMemo); public
    published procedure SBManaSlidChange(Sender: TObject); public  { draft }
    published procedure MsgSendActionBtn; public  { draft }
    published procedure ReplyBtnClick; public  { draft }
    published procedure RMCancelBtnClick; public  { draft }
    published procedure IIOkBtnClick; public  { draft }
    published procedure RelWinKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState); public
  end;
procedure ShowDiplomaticEvent(Dialog: TRelWindow; Event: TDiplomaticActionEventLog; Done: TExecuteDoneEvent);
procedure RefreshRelations(Dialog: TRelWindow);
var
  RelWindow: TRelWindow;

implementation

uses Windows, SysUtils, ImageLib, AOWWinManager, aowIntGfxMod, FontMod, AoWWinMan, AoWPInfoWin;

procedure TRelWindow.RelWindowCreate;
begin
  FActions := TDiplomaticActionList.Create(nil);
  FRaces := TIntegerList.Create;
  FPlayers := TIntegerList.Create;
  FControls := TList.Create;
  FControls.Add(P1I);
  FControls.Add(P2I);
  FControls.Add(P3I);
  FControls.Add(P4I);
  FControls.Add(P5I);
  FControls.Add(P6I);
  FControls.Add(P7I);
  FControls.Add(P8I);
  FControls.Add(P9I);
  FControls.Add(P10I);
  FControls.Add(P11I);
  FControls.Add(P12I);
  FControls.Add(R1I);
  FControls.Add(R2I);
  FControls.Add(R3I);
  FControls.Add(R4I);
  FControls.Add(R5I);
  FControls.Add(R6I);
  FControls.Add(R7I);
  FControls.Add(R8I);
  FControls.Add(R9I);
  FControls.Add(R10I);
  FControls.Add(R11I);
  FControls.Add(R12I);
  FControls.Add(P1CB);
  FControls.Add(P2CB);
  FControls.Add(P3CB);
  FControls.Add(P4CB);
  FControls.Add(P5CB);
  FControls.Add(P6CB);
  FControls.Add(P7CB);
  FControls.Add(P8CB);
  FControls.Add(P9CB);
  FControls.Add(P10CB);
  FControls.Add(P11CB);
  FControls.Add(P12CB);
  FControls.Add(R1CB);
  FControls.Add(R2CB);
  FControls.Add(R3CB);
  FControls.Add(R4CB);
  FControls.Add(R5CB);
  FControls.Add(R6CB);
  FControls.Add(R7CB);
  FControls.Add(R8CB);
  FControls.Add(R9CB);
  FControls.Add(R10CB);
  FControls.Add(R11CB);
  FControls.Add(R12CB);
end;

procedure TRelWindow.RelWindowDestroy;
begin
  FActions.Free;
  FControls.Free;
  FPlayers.Free;
  FRaces.Free;
end;

procedure TRelWindow.SetAction(Action: TDiplomaticAction);
begin
  if Action <> FAction then
  begin
    if FAction <> nil then FAction.Release;
    FAction := Action;
    if FAction <> nil then FAction.AddRef;
  end;
end;

procedure TRelWindow.FinishEvent;
var
  Done: TExecuteDoneEvent;
  Pending, Event: TDiplomaticActionEventLog;
begin
  Pending := FEvent;
  if Pending <> nil then
  begin
    Done := FDone; Event := Pending;
    FDone := nil;
    FEvent := nil;
    if Assigned(Done) then Done(Event);
    if Event <> nil then Event.Release;
  end;
end;



procedure RefreshRelations(Dialog: TRelWindow);
begin
  with Dialog do
    if RelWin.Visible then
    begin
      FillPlayers;
      RelPnl.FAligned := False;
      RelWin.FDrawn := False;
      if FSelectedPlayer <> -1 then HighlightPlayer(FSelectedPlayer);
      if FInfoPlayer <> -1 then
        if RNewActionPnl.Visible then ShowPlayerActions(FInfoPlayer)
        else ShowPlayerInformation(FInfoPlayer)
      else
        if FSelectedRace <> -1 then HighlightRace(FSelectedRace);
      if FInfoRace <> -1 then ShowRaceInformation(FInfoRace);
    end;
end;

procedure TRelWindow.FinishDialog;
begin
  SetAction(nil);
  General.Manager.OverlayPriority := 0;
  FinishEvent;
  AoWHSMap.FTutorialControl.ShowMessage(71, True, True);
end;

procedure TRelWindow.ClearActions;
begin
  SetAction(nil);
  RNewActionPnl.Visible := True;
  RIncomingPnl.Visible := False;
  RMsgEditPnl.Visible := False;
  RSBribePnl.Visible := False;
  RMsgRecPnl.Visible := False;
  IncommingInfoPnl.Visible := False;
  FActions.Clear;
  ActionsLB.Items.Clear;
  SMemo.Items.Clear;
  MMemo.Items.Clear;
  ActionsLBChange(Self);
end;

procedure TRelWindow.ResetChecks;
var
  I: Integer;
  Check: TAOWCheckBox;
begin
  FSelectedIndex := -1;
  RelPnl.FAligned := False;
  RelWin.FDrawn := False;
  PlyrGlow.Alignment.TopOffset := 10;
  for I := 24 to 35 do
  begin
    Check := TAOWCheckBox(FControls[I]);
    Check.Checked := False;
    Check.Alignment.TopOffset := 10;
  end;
  for I := 36 to 47 do
  begin
    Check := TAOWCheckBox(FControls[I]);
    Check.Checked := False;
    Check.Alignment.TopOffset := 185;
  end;
end;

procedure TRelWindow.FillPlayers;
var
  I: Integer;
begin
  FPlayers.Clear;
  for I := 1 to AoWHSMap.FPlayers.GetCount - 1 do
    if (AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(I) <> -1) and
      (AoWHSMap.FPlayers.GetPlayers(I).FStatus = psPlaying) then FPlayers.Add(I);
  for I := 1 to 12 do
    if I <= FPlayers.Count then
    begin
      TAOWCheckBox(FControls[I + 23]).Visible := True;
      TAOWCheckBox(FControls[I + 23]).ToolTipText.Clear;
      TAOWCheckBox(FControls[I + 23]).ToolTipText.Add(AoWHSMap.FPlayers.GetPlayers(FPlayers[I - 1]).GetName);
    end
    else TAOWCheckBox(FControls[I + 23]).Visible := False;
  PlyrGlow.Alignment.LeftOffset := FPlayers.IndexOf(AoWHSMap.FSeatedPlayer) * 51 - 37 + 51;
  PlyrGlow.FAligned := False;
end;

procedure TRelWindow.ShowRelations(Player: Integer);
var
  I, Index: Integer;
begin
  ClearActions;
  ResetChecks;
  General.Manager.OverlayPriority := 49;
  FRaces.Clear;
  for I := 0 to AoWHSMap.FRaces.GetCount - 1 do
    if AoWHSMap.FRaces.GetRace(I).FEnabled then FRaces.Add(I);
  for I := 0 to 11 do
    if I < FRaces.Count then
    begin
      TAOWCheckBox(FControls[I + 36]).Visible := True;
      TAOWCheckBox(FControls[I + 36]).ToolTipText.Clear;
      TAOWCheckBox(FControls[I + 36]).ToolTipText.Add(TranslateRStr(RaceNamesPluralRStr[AoWHSMap.FRaces.GetRace(FRaces[I]).FRace]));
    end
    else TAOWCheckBox(FControls[I + 36]).Visible := False;
  FillPlayers;
  FGlowIntensity := 50;
  FGlowIncreasing := False;
  RelWin.Visible := True;
  TAOWCheckBox(FControls[Player + 23]).Checked := True;
  Index := FPlayers.IndexOf(AoWHSMap.FSeatedPlayer);
  TAOWCheckBox(FControls[Index + 24]).Checked := True;
  P1CBChange(TAOWCheckBox(FControls[Index + 24]));
  AoWHSMap.FTutorialControl.ShowMessage(65, True, True);
end;

procedure TRelWindow.ShowPlayerActions(Player: Shortint);
var
  Selected, I: Integer;
begin
  ClearActions;
  HighlightPlayer(Player);
  ShowPlayerInformation(Player);
  Selected := ActionsLB.Selected;
  AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).ListDiplomaticActions(Player, FActions);
  for I := 0 to FActions.GetCount - 1 do
    ActionsLB.Items.AddObject(FActions.GetDiplomaticActions(I).GetName(AoWHSMap.FSeatedPlayer), FActions.GetDiplomaticActions(I));
  ActionsLB.Selected := Selected;
  ActionsLBChange(Self);
  ActionPnl.Visible := True;
end;

procedure TRelWindow.ShowPlayerInformation(Player: Shortint);
var
  Relation: TDiplomaticRelation;
begin
  FInfoPlayer := Player;
  FInfoRace := -1;
  FaceShadow.Visible := True;
  NoContact.Visible := False;
  PlStatV.Visible := True;
  PlStatIcn.Visible := True;
  PlStatLbl.Visible := True;
  LInfoPlayerPnl.Visible := True;
  LInfoRacePnl.Visible := False;
  LShield.CurrentImage := AoWHSMap.FPlayers.GetPlayers(Player).FPlayerRace + 26;
  LShield.Visible := True;
  RShield.CurrentImage := LShield.CurrentImage;
  RShield.Visible := True;
  NoContact.Visible := AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(Player) = -1;
  APlayer.Visible := not NoContact.Visible;
  OfTheLbl.Visible := APlayer.Visible;
  PRaceLbl.Visible := APlayer.Visible;
  if AoWHSMap.FPlayers.GetPlayers(Player).GetFirstDaySeen(AoWHSMap.FSeatedPlayer) <> -1 then
  begin
    if Player <> AoWHSMap.FSeatedPlayer then
    begin
      Relation := AoWHSMap.FPlayers.GetDiplomaticRelation(Player, AoWHSMap.FSeatedPlayer);
      PlStatV.Text := TranslateRStr(TDiplomaticRelationRStr[Relation]);
      if Relation <> drUnknown then PlStatIcn.CurrentImage := Ord(Relation) + 8
      else PlStatIcn.CurrentImage := 50;
    end
    else
    begin
      PlStatIcn.Visible := False;
      PlStatLbl.Visible := False;
      PlStatV.Visible := False;
    end;
  end
  else
  begin
    PlStatIcn.Visible := False;
    PlStatV.Text := TranslateRStr(NoContactRStr);
  end;
  APlayer.Text := AoWHSMap.FPlayers.GetPlayers(Player).GetName;
  OfTheLbl.Text := PInfoW.LeadL.Text;
  PRaceLbl.Text := TranslateRStr(RaceNamesPluralRStr[AoWHSMap.FPlayers.GetPlayers(Player).FPlayerRace]);
  if AoWHSMap.FPlayers.GetPlayers(Player).FPlayerType in [ptHuman, ptCPU1, ptCPU2, ptCPU3, ptCPU4, ptCPU5] then
  begin
    case AoWHSMap.FPlayers.GetPlayers(Player).FPlayerType of
      ptCPU1: APlyrIcon.CurrentImage := 1;
      ptCPU2: APlyrIcon.CurrentImage := 2;
      ptCPU3: APlyrIcon.CurrentImage := 3;
      ptCPU4: APlyrIcon.CurrentImage := 4;
      ptCPU5: APlyrIcon.CurrentImage := 5;
    else APlyrIcon.CurrentImage := 0;
    end;
    APlyrIcon.Visible := True;
  end
  else APlyrIcon.Visible := False;
  APlyrType.Text := TranslateRStr(TPlayerTypeRStr[AoWHSMap.FPlayers.GetPlayers(Player).FPlayerType]);
end;

procedure TRelWindow.HighlightPlayer(Player: Shortint);
var
  I: Integer;
  Check: TAOWCheckBox;
begin
  ResetChecks;
  FSelectedPlayer := Player;
  FSelectedRace := -1;
  FSelectedIndex := FPlayers.IndexOf(Player);
  if FSelectedIndex <> -1 then
  begin
    Check := TAOWCheckBox(FControls[FSelectedIndex + 24]);
    Check.Alignment.TopOffset := 20;
    Check.Checked := True;
    if AoWHSMap.FSeatedPlayer = Player then PlyrGlow.Alignment.TopOffset := Check.Alignment.TopOffset;
  end;
  for I := 0 to 11 do
  begin
    if I < FPlayers.Count then
    begin
      TAOWImage(FControls[I]).Visible := True;
      if FPlayers[I] = Player then TAOWImage(FControls[I]).CurrentImage := 2
      else if I > FRaces.Count then TAOWImage(FControls[I]).CurrentImage := 0
      else TAOWImage(FControls[I]).CurrentImage := 1;
    end
    else TAOWImage(FControls[I]).CurrentImage := 2;
    case TAOWImage(FControls[I]).CurrentImage of
    1: begin
      TAOWImage(FControls[I]).ToolTipText.Clear;
      if FSelectedPlayer <> -1 then
        if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(FSelectedPlayer) <> -1 then
          if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(FPlayers[I]) <> -1 then
            if AoWHSMap.FPlayers.GetPlayers(FSelectedPlayer).GetFirstDaySeen(FPlayers[I]) <> -1 then
              TAOWImage(FControls[I]).ToolTipText.Add(TDiplomaticRelationRStr[
                AoWHSMap.FPlayers.GetDiplomaticRelation(FSelectedPlayer, FPlayers[I])]);
    end;
    else TAOWImage(FControls[I]).ToolTipText.Clear;
    end;
  end;
  for I := 0 to 11 do
  begin
    if I < FRaces.Count then TAOWImage(FControls[I + 12]).CurrentImage := 4
    else TAOWImage(FControls[I + 12]).CurrentImage := 5;
    case TAOWImage(FControls[I + 12]).CurrentImage of
    4: begin
      TAOWImage(FControls[I + 12]).ToolTipText.Clear;
      if FSelectedPlayer <> -1 then
        if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(FSelectedPlayer) <> -1 then
          TAOWImage(FControls[12 + I]).ToolTipText.Add(
            TranslateRStr(TStatusRStr[AoWHSMap.FRaces.GetRace(FRaces[I]).GetPlayerRelation(FSelectedPlayer)]) +
            ' (' + IntToStr(AoWHSMap.FRaces.GetRace(FRaces[I]).GetPlayerRelationValue(FSelectedPlayer)) + '%)');
    end;
    else TAOWImage(FControls[I + 12]).ToolTipText.Clear;
    end;
  end;
end;

procedure TRelWindow.ShowRaceInformation(Race: Byte);
begin
  FInfoPlayer := -1;
  FInfoRace := Race;
  LShield.Visible := False;
  RShield.Visible := False;
  FaceShadow.Visible := True;
  ActionPnl.Visible := True;
  LInfoPlayerPnl.Visible := False;
  LInfoRacePnl.Visible := True;
  RlRelIcn.CurrentImage := Ord(AoWHSMap.FRaces.GetRace(Shortint(Race)).GetPlayerRelation(AoWHSMap.FSeatedPlayer)) + 11;
  RlRelV.Text := TranslateRStr(TStatusRStr[AoWHSMap.FRaces.GetRace(Shortint(Race)).GetPlayerRelation(AoWHSMap.FSeatedPlayer)]);
  ARace2.Text := TranslateRStr(RaceNamesPluralRStr[Shortint(Race)]);
  case Race of
    0..3: begin
      AAlignmentLbl.Text := AoWE.Format(TranslateRStr(AlignmentXRStr), [TranslateRStr(NeutralRStr)]);
      AAlignment.CurrentImage := 33;
    end;
    4..7: begin
      AAlignmentLbl.Text := AoWE.Format(TranslateRStr(AlignmentXRStr), [TranslateRStr(GoodRStr)]);
      AAlignment.CurrentImage := 31;
    end;
    8..11: begin
      AAlignmentLbl.Text := AoWE.Format(TranslateRStr(AlignmentXRStr), [TranslateRStr(EvilRStr)]);
      AAlignment.CurrentImage := 35;
    end;
  end;
end;

procedure TRelWindow.HighlightRace(Race: Shortint);
var
  I, Index: Integer;
  Check: TAOWCheckBox;
begin
  ResetChecks;
  FSelectedPlayer := -1;
  FSelectedRace := Race;
  Index := FRaces.IndexOf(Race); Check := FControls[Index + 36];
  Check.Alignment.TopOffset := 175;
  Check.Checked := True;
  FSelectedIndex := Check.Tag;
  for I := 0 to 11 do
  begin
    if I < FPlayers.Count then TAOWImage(FControls[I]).CurrentImage := 1
    else TAOWImage(FControls[I]).CurrentImage := 2;
    case TAOWImage(FControls[I]).CurrentImage of
    1: begin
      TAOWImage(FControls[I]).ToolTipText.Clear;
      if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(FPlayers[I]) <> -1 then
        TAOWImage(FControls[I]).ToolTipText.Add(
          TranslateRStr(TStatusRStr[AoWHSMap.FRaces.GetRace(FSelectedRace).GetPlayerRelation(FPlayers[I])]) +
          ' (' + IntToStr(AoWHSMap.FRaces.GetRace(FSelectedRace).GetPlayerRelationValue(FPlayers[I])) + '%)');
    end;
    else TAOWImage(FControls[I]).ToolTipText.Clear;
    end;
  end;
  for I := 0 to 11 do
  begin
    TAOWImage(FControls[I + 12]).CurrentImage := 5;
    TAOWImage(FControls[I + 12]).ToolTipText.Clear;
  end;
end;

{ The original unit was longer: the line number compiled into the Assert in ShowDiplomaticEvent (663) proves that 53 more lines preceded it. Their content is unknown; the blank lines below keep the Assert line number identical. }





























procedure ShowDiplomaticEvent(Dialog: TRelWindow; Event: TDiplomaticActionEventLog; Done: TExecuteDoneEvent);
begin
  with Dialog do
  begin
    ClearActions;
    ResetChecks;
    Assert(FEvent = nil);
    FDone := Done;
    FEvent := Event; FEvent.AddRef;
    if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).FStatus = psPlaying then
    begin
      ShowRelations(Event.FAction.FTarget);
      SetAction(Event.FAction);
      case FAction.FActionType of
        daSendMessage:
          begin
            HighlightPlayer(FAction.FSource); ShowPlayerInformation(FAction.FSource);
            RNewActionPnl.Visible := False; RMsgRecPnl.Visible := True;
            RMMemo.Items.Text := FAction.FMessage.Text;
            RMHeaderLbl.Text := AoWE.Format(TranslateRStr(MessageFromXRStr),
              [AoWHSMap.FPlayers.GetPlayers(FAction.FSource).GetName]);
          end;
        daSendMessageAsY:
          begin
            HighlightPlayer(FAction.FOtherPlayer); ShowPlayerInformation(FAction.FOtherPlayer);
            RNewActionPnl.Visible := False; RMsgRecPnl.Visible := True;
            RMMemo.Items.Text := FAction.FMessage.Text;
            RMHeaderLbl.Text := AoWE.Format(TranslateRStr(MessageFromXRStr),
              [AoWHSMap.FPlayers.GetPlayers(FAction.FOtherPlayer).GetName]);
          end;
        daOfferPeace, daProposeAlliance, daMakeTribute, daBreakAllianceWithY, daDeclareWarToY:
          begin
            RNewActionPnl.Visible := False;
            if FAction.FReaction = darNone then
            begin
              HighlightPlayer(FAction.FSource); ShowPlayerInformation(FAction.FSource);
              RIncomingPnl.Visible := True;
              MBGoldBribeV.Text := IntToStr(FAction.FGold); MBManaBribeV.Text := IntToStr(FAction.FMana);
              MMemo.Items.Text := FAction.FMessage.Text;
              case FAction.FActionType of
                daOfferPeace: MIcon.CurrentImage := 8;
                daProposeAlliance: MIcon.CurrentImage := 10;
                daDeclareWarToY: MIcon.CurrentImage := 47;
                daBreakAllianceWithY: MIcon.CurrentImage := 47;
                daMakeTribute: MIcon.CurrentImage := 48;
              end;
            end
            else if (AoWHSMap.FSeatedPlayer = FAction.FSource) and (FAction.FReaction <> TDiplomaticActionReaction(3)) then
            begin
              HighlightPlayer(FAction.FTarget); ShowPlayerInformation(FAction.FTarget);
              RNewActionPnl.Visible := False; IncommingInfoPnl.Visible := True;
              IIMemo.Items.Text := FAction.FMessage.Text;
              case FAction.FActionType of
                daOfferPeace: IIIcon.CurrentImage := 8;
                daProposeAlliance: IIIcon.CurrentImage := 10;
                daDeclareWarToY: IIIcon.CurrentImage := 47;
                daBreakAllianceWithY: IIIcon.CurrentImage := 47;
                daMakeTribute: IIIcon.CurrentImage := 48;
              end;
            end
            else
            begin
              FinishEvent;
              if FAction.FReaction = TDiplomaticActionReaction(3) then ShowPlayerActions(FAction.FTarget)
              else ShowPlayerActions(FAction.FSource);
            end;
          end;
        daDeclareWar, daBreakAlliance:
        begin
          if FAction.FSource = AoWHSMap.FSeatedPlayer then
          begin FinishEvent; ShowPlayerActions(FAction.FTarget); end
          else if FAction.FTarget = AoWHSMap.FSeatedPlayer then
          begin
            HighlightPlayer(FAction.FSource); ShowPlayerInformation(FAction.FSource);
            RNewActionPnl.Visible := False; IncommingInfoPnl.Visible := True;
            IIMemo.Items.Text := FAction.FMessage.Text;
            case FAction.FActionType of
              daDeclareWar: IIIcon.CurrentImage := 9;
              daBreakAlliance: IIIcon.CurrentImage := 8;
            end;
          end
          else begin FinishEvent; ShowPlayerActions(FAction.FSource); end;
        end;
        daThreatenToAttack:
          begin
            HighlightPlayer(FAction.FSource); ShowPlayerInformation(FAction.FSource);
            RNewActionPnl.Visible := False; IncommingInfoPnl.Visible := True;
            IIMemo.Items.Text := FAction.FMessage.Text;
            IIIcon.CurrentImage := 46;
          end;
      end;
    end
    else FinishDialog;
  end;
end;

procedure TRelWindow.ExitClick;
begin
  General.PlayButtonSound(0);
  RelWin.Visible := False;
end;

procedure TRelWindow.P1CBChange(Sender: TObject);
var
  Check: TAOWCheckBox;
begin
  Check := TAOWCheckBox(Sender);
  if Check.Checked then General.PlayButtonSound(1) else General.PlayButtonSound(2);
  RelPnl.FAligned := False;
  RelWin.FDrawn := False;
  if Check.Checked then
    if FAction = nil then ShowPlayerActions(FPlayers[Check.Tag])
    else HighlightPlayer(FPlayers[Check.Tag]);
end;

procedure TRelWindow.R1CBChange(Sender: TObject);
var
  Check: TAOWCheckBox;
begin
  Check := TAOWCheckBox(Sender);
  if Check.Checked then General.PlayButtonSound(1) else General.PlayButtonSound(2);
  RelPnl.FAligned := False;
  if FAction = nil then
  begin
    ClearActions;
    HighlightRace(FRaces[Check.Tag - 20]);
    ShowRaceInformation(FRaces[Check.Tag - 20]);
  end
  else HighlightRace(FRaces[Check.Tag - 20]);
end;

procedure TRelWindow.P1CBPreDraw(Sender: TAoWComponent; Surface: TSurfaceDesc);
var
  Player: Shortint;
  R: TRect; Component: TAoWComponent;
begin
  Component := Sender; with Component do
    if Tag < FPlayers.Count then
    begin
      Player := FPlayers[Tag];
      if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(Player) = -1 then IntGfxMod.RelWin[28].ShowClipped(WinLeft, WinTop, Surface)
      else
      begin
        R := Rect(WinLeft + 1, WinTop + 1, WinLeft + WinWidth - 1, WinTop + WinHeight - 1);
        if AoWHSMap.FPlayers.GetPlayers(Player).GetFace <> nil then
          AoWHSMap.FPlayers.GetPlayers(Player).GetFace.ShowStretched(R, Surface);
      end;
      IntGfxMod.RelWin[AoWHSMap.FPlayers.GetPlayers(Player).FPlayerRace + 16].ShowClipped(WinLeft, WinTop, Surface);
    end;
end;

procedure TRelWindow.R1CBPreDraw(Sender: TObject; Surface: TSurfaceDesc);
var
  Control: TAoWComponent;
  Race: Shortint;
  R: TRect;
  Action: TDiplomaticAction;
  Modifier: Integer;
begin
  Control := TAoWComponent(Sender);
  with Control do
    if Tag - 20 < FRaces.Count then
    begin
      Race := FRaces[Tag - 20];
      R := Rect(WinLeft + 1, WinTop + 1, WinLeft + WinWidth - 1, WinTop + WinHeight - 1);
      AoWHSSet.FRaceResources.GetRaceResource(Race).GetFace.ShowStretched(R, Surface);
      Action := FAction;
      if (Action = nil) and RNewActionPnl.Visible and (ActionsLB.Selected <> -1) then
        Action := TDiplomaticAction(ActionsLB.Items.Objects[ActionsLB.Selected]);
      if Action <> nil then
      begin
        Modifier := Action.GetRelationModifier(AoWHSMap.FSeatedPlayer, Race);
        if Modifier <> 0 then
        begin
          FontModule.Age10.Color := $FFFFFF;
          FontModule.Age10.SetTextCentered(R.Left + (R.Right - R.Left) div 2, R.Top + 50, IntToStr(Modifier), Surface);
        end;
      end;
    end;
end;

procedure TRelWindow.P1IDraw(Sender: TObject; Surface: TSurfaceDesc); { Tried typed component Sender without cast; no exact match. }
var
  Player: Integer;
  Relation: TDiplomaticRelation;
  Image: Integer;
begin
  with TAoWComponent(Sender) do
    if (FPlayers.Count > Tag) and (Tag <> FSelectedIndex) then
    begin
      Player := FPlayers[Tag];
      if FSelectedPlayer <> -1 then
      begin
        if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(FSelectedPlayer) <> -1 then
          if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(Player) <> -1 then
            if AoWHSMap.FPlayers.GetPlayers(FSelectedPlayer).GetFirstDaySeen(Player) <> -1 then
            begin
              Relation := AoWHSMap.FPlayers.GetDiplomaticRelation(FSelectedPlayer, Player);
              if Relation <> drUnknown then Image := Ord(Relation) + 8 else Image := 50;
              IntGfxMod.RelWin[Image].Show(WinLeft, WinTop + 8, Surface);
            end;
      end
      else if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(Player) <> -1 then
        IntGfxMod.RelWin[Ord(AoWHSMap.FRaces.GetRace(FSelectedRace).GetPlayerRelation(Player)) + 11].ShowClipped(WinLeft, WinTop + 8, Surface);
    end;
end;

procedure TRelWindow.R1IDraw(Sender: TAoWComponent; Surface: TSurfaceDesc);
var RaceIndex: Integer; S: TAoWComponent; begin
  S := Sender; with S do
    if (FSelectedPlayer <> -1) and (Tag - 20 < FRaces.Count) then
      if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(FSelectedPlayer) <> -1 then
        begin RaceIndex := FRaces[Tag - 20]; IntGfxMod.RelWin[Ord(AoWHSMap.FRaces.GetRace(RaceIndex).GetPlayerRelation(FSelectedPlayer)) + 11].ShowClipped(WinLeft, WinTop + 15, Surface); end;
end;

procedure TRelWindow.MAcceptBtnClick;
var
  Reason: string;
  Action: TDiplomaticAction;
begin
  General.PlayButtonSound(0);
  Action := FAction;
  if Action <> nil then
    if Action.Accept(Reason) then
    begin
      FinishEvent;
      ShowPlayerActions(FAction.FSource);
    end
    else AoWHSMap.ShowMessage(Reason);
end;

procedure TRelWindow.MRejectBtnClick;
var
  Reason: string;
  Action: TDiplomaticAction;
begin
  General.PlayButtonSound(0);
  Action := FAction;
  if Action <> nil then
    if Action.Reject(Reason) then
    begin
      FinishEvent;
      ShowPlayerActions(FAction.FSource);
    end
    else AoWHSMap.ShowMessage(Reason);
end;

procedure TRelWindow.PlyrGlowUpdate;
begin
  if FGlowIncreasing then Inc(FGlowIntensity) else Dec(FGlowIntensity);
  if FGlowIntensity = 20 then FGlowIncreasing := True
  else if FGlowIntensity = 50 then FGlowIncreasing := False;
  PlyrGlow.FDrawn := False;
end;

procedure TRelWindow.PlyrGlowDraw(Sender: TObject; Surface: TSurfaceDesc);
begin
  IntGfxMod.RelWin[44].ShowBlended(PlyrGlow.WinLeft, PlyrGlow.WinTop, Surface, IntensityBlendTable.LookupTables[FGlowIntensity]);
end;

procedure TRelWindow.FaceFrPreDraw(Sender: TObject; Surface: TSurfaceDesc);
var
  R: TRect;
begin
  R := Rect(FaceFr.WinLeft + 1, FaceFr.WinTop, FaceFr.WinLeft + FaceFr.WinWidth, FaceFr.WinTop + FaceFr.WinHeight);
  if FAction = nil then
  begin
    if FSelectedPlayer <> -1 then
    begin
      if AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).GetFirstDaySeen(FSelectedPlayer) <> -1 then
        AoWHSMap.FPlayers.GetPlayers(FSelectedPlayer).FLeader.ShowFace(R, Surface);
    end
    else AoWHSSet.FRaceResources.GetRaceResource(FSelectedRace).GetFace.Show(FaceFr.WinLeft + 1, FaceFr.WinTop + 3, Surface);
  end
  else
  begin
    if (FEvent <> nil) and (FEvent.FAction.FActionType = daSendMessageAsY) then
      AoWHSMap.FPlayers.GetPlayers(FEvent.FAction.FOtherPlayer).FLeader.ShowFace(R, Surface)
    else if FAction.FSource = AoWHSMap.FSeatedPlayer then
      AoWHSMap.FPlayers.GetPlayers(FAction.FTarget).FLeader.ShowFace(R, Surface)
    else if FAction.FReaction = darNone then
      AoWHSMap.FPlayers.GetPlayers(FAction.FSource).FLeader.ShowFace(R, Surface)
    else AoWHSMap.FPlayers.GetPlayers(FAction.FTarget).FLeader.ShowFace(R, Surface);
  end;
end;

procedure TRelWindow.SBGoldSlidChange(Sender: TObject);
begin
  if FAction <> nil then FAction.FGold := SBGoldSlid.Position;
  SBGoldV.Text := IntToStr(SBGoldSlid.Position);
end;

procedure TRelWindow.SBManaSlidChange(Sender: TObject);
begin
  if FAction <> nil then FAction.FMana := SBManaSlid.Position;
  SBManaV.Text := IntToStr(SBManaSlid.Position);
end;

procedure TRelWindow.RelWinHide;
begin
  FinishDialog;
end;

procedure TRelWindow.ASelectClick;
var
  Reason: string;
begin
  if ActionsLB.Selected <> -1 then
  begin
    SetAction(TDiplomaticAction(ActionsLB.Items.Objects[ActionsLB.Selected]));
    case FAction.FActionType of
      daDeclareWar, daThreatenToAttack, daBreakAlliance:
        if not FAction.Send(Reason) then AoWHSMap.ShowMessage(Reason);
      daOfferPeace, daProposeAlliance, daMakeTribute, daBreakAllianceWithY, daDeclareWarToY:
      begin
        RNewActionPnl.Visible := False;
        SBIcon.Visible := True;
        RSBribePnl.Visible := True;
        SBGoldSlid.Position := 0;
        SBManaSlid.Position := 0;
        SBGoldSlid.Max := AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).FGems;
        SBManaSlid.Max := AoWHSMap.FPlayers.GetPlayers(AoWHSMap.FSeatedPlayer).FMagicControl.FMana;
        SBManaSlidChange(nil);
        SBGoldSlidChange(nil);
        BribeHeaderLbl.Text := FAction.GetName(AoWHSMap.FSeatedPlayer);
        case FAction.FActionType of
          daOfferPeace: SBIcon.CurrentImage := 8;
          daProposeAlliance: SBIcon.CurrentImage := 10;
          daMakeTribute: SBIcon.CurrentImage := 48;
          daDeclareWarToY: SBIcon.CurrentImage := 47;
          daBreakAllianceWithY: SBIcon.CurrentImage := 47;
        else SBIcon.Visible := False;
        end;
      end;
      daSendMessage, daSendMessageAsY:
      begin
        RNewActionPnl.Visible := False;
        RMsgEditPnl.Visible := True;
      end;
    end;
  end;
end;

procedure TRelWindow.ActionsLBChange(Sender: TObject);
begin
  RelPnl.FDrawn := False;
  if ActionsLB.Selected <> -1 then
  begin
    ASelect.ILIndexDown := 37;
    ASelect.ILIndexLit := 40;
    ASelect.ILIndexUp := 34;
  end
  else
  begin
    ASelect.ILIndexDown := 46;
    ASelect.ILIndexLit := 49;
    ASelect.ILIndexUp := 43;
  end;
end;

procedure TRelWindow.CancelSelectedAction;
begin
  if FEvent <> nil then FinishEvent;
  ShowPlayerActions(FAction.FTarget);
  RNewActionPnl.Visible := True;
  RSBribePnl.Visible := False;
  RMsgEditPnl.Visible := False;
end;

procedure TRelWindow.ChangeActionMessage(Sender: TAOWMemo);
begin
  if FAction <> nil then FAction.FMessage.Text := Sender.Items.Text;
end;

procedure TRelWindow.MsgSendActionBtn;
var
  Reason: string;
  Player: Shortint;
  Action: TDiplomaticAction;
begin
  Action := FAction;
  if Action <> nil then
    if Action.Send(Reason) then
    begin
      Player := FAction.FTarget;
      if (FEvent <> nil) and (FEvent.FAction.FActionType = daSendMessageAsY) then
        Player := FEvent.FAction.FOtherPlayer;
      FinishEvent;
      ShowPlayerActions(Player);
    end
    else AoWHSMap.ShowMessage(Reason);
end;

procedure TRelWindow.ReplyBtnClick;
var
  Action: TDiplomaticAction;
begin
  Action := AoWHSMap.FPlayers.GetPlayers(FAction.FTarget).CreateDiplomaticAction(daSendMessage, FAction.FSource, -1);
  ClearActions;
  SetAction(Action);
  RNewActionPnl.Visible := False;
  RMsgEditPnl.Visible := True;
end;

procedure TRelWindow.RMCancelBtnClick;
begin
  if FEvent <> nil then FinishEvent;
  ShowPlayerActions(FAction.FSource);
end;

procedure TRelWindow.IIOkBtnClick;
begin
  FinishEvent;
  if FAction.FSource = AoWHSMap.FSeatedPlayer then ShowPlayerActions(FAction.FTarget)
  else ShowPlayerActions(FAction.FSource);
end;

procedure TRelWindow.RelWinKeyDown(Sender: TObject; var Key: Word; Shift: TShiftState);
begin
  if Key = 27 then RelWin.Visible := False;
end;

end.
